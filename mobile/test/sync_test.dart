import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:trineo_rush/data/api_client.dart';
import 'package:trineo_rush/data/race_store.dart';
import 'package:trineo_rush/domain/lap.dart';
import 'package:trineo_rush/domain/sync_service.dart';

/// Imita el contrato HTTP del backend.
class FakeServer {
  final laps = <String, Map<String, dynamic>>{};
  final batches = <List<String>>[];
  final cursors = <String?>[];
  bool offline = false;
  bool loseBatchResponse = false;
  bool databaseDown = false;

  http.Client get client => MockClient((request) async {
    if (offline) throw const SocketException('sin red');
    if (request.url.path == '/sync/batch') {
      final sent = (jsonDecode(request.body)['laps'] as List)
          .cast<Map<String, dynamic>>();
      batches.add([for (final lap in sent) lap['id'] as String]);
      final results = [for (final lap in sent) _register(lap)];
      if (loseBatchResponse) throw const SocketException('conexión cortada');
      return _json({'results': results});
    }
    cursors.add(request.url.queryParameters['updated_after']);
    final trackId = request.url.queryParameters['track_id'];
    final board = laps.values.where((l) => l['track_id'] == trackId).toList()
      ..sort((a, b) => (a['lap_ms'] as int).compareTo(b['lap_ms'] as int));
    // Una fila por piloto: la primera ya es su mejor vuelta.
    final seen = <String>{};
    board.retainWhere((lap) => seen.add(lap['pilot_id'] as String));
    return _json({
      'track_id': trackId,
      'server_time': '2026-12-24T20:00:00.123456Z',
      'changed': true,
      'entries': [
        for (final (i, lap) in board.indexed)
          {
            'pilot_id': lap['pilot_id'],
            'lap_ms': lap['lap_ms'],
            'points': i == 0 ? 25 : 18,
            'position': i + 1,
          },
      ],
    });
  });

  Map<String, Object?> _register(Map<String, dynamic> lap) {
    if (databaseDown) {
      return {'id': lap['id'], 'status': 'error', 'code': 'unavailable'};
    }
    if ((lap['lap_ms'] as int) <= 40000) {
      return {
        'id': lap['id'],
        'status': 'rejected',
        'code': 'lap_too_fast',
        'message': 'muy rápida',
      };
    }
    laps[lap['id'] as String] = lap;
    return {'id': lap['id'], 'status': 'synced'};
  }

  http.Response _json(Object body) => http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    200,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  sqfliteFfiInit();
  late Directory dir;
  late RaceStore store;
  late FakeServer server;

  Future<RaceStore> openStore() =>
      RaceStore.openAt(databaseFactoryFfi, p.join(dir.path, 'test.db'));

  setUp(() async {
    dir = await Directory.systemTemp.createTemp('trineo');
    store = await openStore();
    server = FakeServer();
  });
  tearDown(() async {
    await store.close();
    await dir.delete(recursive: true);
  });

  Future<SyncReport> sync() =>
      SyncService(store).sync(ApiClient('http://prueba', server.client));

  Lap lap(String id, {int ms = 50000, String pilot = 'nilo'}) => Lap(
    id: id,
    pilotId: pilot,
    trackId: 'aldea-nevada',
    lapMs: ms,
    recordedAt: '2026-12-24T20:00:00.000Z',
  );

  Future<Map<String, SyncStatus>> statuses() async => {
    for (final lap in await store.allLaps()) lap.id: lap.status,
  };

  test(
    'sin red: se guardan, sobreviven al reinicio y siguen pendientes',
    () async {
      server.offline = true;
      await store.insertLap(lap('a'));
      await store.insertLap(lap('b', pilot: 'bruma'));
      final report = await sync();
      expect((report.synced, report.stillPending), (0, 2));
      expect(report.error, isNotNull);

      await store.close();
      store = await openStore();
      expect(await statuses(), {
        'a': SyncStatus.pending,
        'b': SyncStatus.pending,
      });
      final board = await store.leaderboard('aldea-nevada');
      expect(board.every((row) => row.provisional), isTrue);
    },
  );

  test('sincronizar dos veces no reenvía ni duplica', () async {
    await store.insertLap(lap('a'));
    await store.insertLap(lap('b', pilot: 'bruma'));
    expect((await sync()).synced, 2);
    expect((await sync()).synced, 0);
    expect(server.batches, [
      ['a', 'b'],
    ]);
  });

  test('una respuesta perdida se reintenta con el mismo UUID', () async {
    await store.insertLap(lap('a'));
    server.loseBatchResponse = true;
    expect((await sync()).stillPending, 1);
    server.loseBatchResponse = false;
    expect((await sync()).synced, 1);
    expect(server.batches, [
      ['a'],
      ['a'],
    ]);
    expect(server.laps.length, 1);
  });

  test('las rechazadas guardan el motivo y no se reenvían', () async {
    await store.insertLap(lap('mala', ms: 39000));
    expect((await sync()).rejected, 1);
    final saved = (await store.allLaps()).single;
    expect(saved.status, SyncStatus.rejected);
    expect(
      (saved.rejectCode, saved.rejectMessage),
      ('lap_too_fast', 'muy rápida'),
    );
    await sync();
    expect(server.batches.length, 1);
    expect(await store.leaderboard('aldea-nevada'), isEmpty);
  });

  test("con 'error' la vuelta sigue pendiente y se reintenta", () async {
    await store.insertLap(lap('a'));
    server.databaseDown = true;
    final report = await sync();
    expect((report.synced, report.rejected, report.stillPending), (0, 0, 1));
    server.databaseDown = false;
    expect((await sync()).synced, 1);
    expect(await statuses(), {'a': SyncStatus.synced});
  });

  test(
    'lote de 3 con la base caída: vuelven a pendientes y se reintentan',
    () async {
      for (final id in ['a', 'b', 'c']) {
        await store.insertLap(lap(id));
      }
      server.databaseDown = true;
      final failed = await sync();
      expect((failed.synced, failed.rejected, failed.stillPending), (0, 0, 3));
      expect(await statuses(), {
        for (final id in ['a', 'b', 'c']) id: SyncStatus.pending,
      });

      server.databaseDown = false;
      final retried = await sync();
      expect((retried.synced, retried.stillPending), (3, 0));
      // El mismo lote dos veces, con los mismos UUID y en el mismo orden.
      expect(server.batches, [
        ['a', 'b', 'c'],
        ['a', 'b', 'c'],
      ]);
      expect(server.laps.length, 3);
    },
  );

  test('los lotes no superan el máximo del servidor', () async {
    for (var i = 0; i < 201; i++) {
      await store.insertLap(lap('v$i'));
    }
    expect((await sync()).synced, 201);
    expect([for (final b in server.batches) b.length], [200, 1]);
  });

  test(
    'la tabla descargada se lee sin red y el cursor vuelve intacto',
    () async {
      await store.insertLap(lap('a'));
      await sync();
      server.offline = true;
      final row = (await store.leaderboard('aldea-nevada')).single;
      expect((row.lapMs, row.points), (50000, 25));

      server.offline = false;
      server.cursors.clear();
      await sync();
      expect(server.cursors.toSet(), {'2026-12-24T20:00:00.123456Z'});

      await store.clearServerCache();
      expect(await store.cursor('aldea-nevada'), isNull);
      expect((await store.allLaps()).length, 1);
    },
  );

  test('sin cambios, la tabla guardada se conserva', () async {
    await store.insertLap(lap('a'));
    await sync();
    await store.applyLeaderboard(
      'aldea-nevada',
      const LeaderboardUpdate(serverTime: 'z', changed: false, entries: []),
    );
    expect((await store.leaderboard('aldea-nevada')).length, 1);
    expect(await store.cursor('aldea-nevada'), 'z');
  });
}
