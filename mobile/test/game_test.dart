import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trineo_rush/domain/catalog.dart';
import 'package:trineo_rush/game/game_message.dart';
import 'package:trineo_rush/game/game_server.dart';

void main() {
  test('los mensajes del juego se validan', () {
    expect(
      GameMessage.parse('{"type":"lap","lapMs":57677}'),
      isA<LapFinished>().having((m) => m.lapMs, 'lapMs', 57677),
    );
    expect(GameMessage.parse('{"type":"exit"}'), isA<ExitRequested>());
    for (final bad in [
      'no es json',
      '[]',
      '{"type":"lap"}',
      '{"type":"lap","lapMs":-1}',
      '{"type":"lap","lapMs":"57677"}',
      '{"type":"otro"}',
    ]) {
      expect(GameMessage.parse(bad), isNull, reason: bad);
    }
  });

  test('el servidor local entrega solo los archivos del juego', () async {
    final server = await GameServer.start(
      load: (key) async => key == 'assets/game/models/x.glb'
          ? ByteData.sublistView(utf8.encode('modelo'))
          : throw FlutterError('no existe'),
    );
    final client = HttpClient();
    addTearDown(() async {
      client.close(force: true);
      await server.close();
    });
    final base = server.url({'track': 'a'});
    expect(server.owns(base), isTrue);
    expect(server.owns(Uri.parse('https://ejemplo.com/index.html')), isFalse);

    Future<(int, String?)> get(String path) async {
      final response = await (await client.getUrl(base.resolve(path))).close();
      await response.drain<void>();
      return (response.statusCode, response.headers.contentType?.mimeType);
    }

    expect(await get('/models/x.glb'), (200, 'model/gltf-binary'));
    expect((await get('/models/falta.glb')).$1, 404);
    expect((await get('/%2e%2e/secreto.json')).$1, 404);
    expect((await get('/')).$1, 404);
  });

  test('cada piloto y cada circuito tiene su modelo y sus datos', () {
    for (final pilot in pilots) {
      final model = File('assets/game/models/piloto-${pilot.id}.glb');
      expect(model.existsSync(), isTrue, reason: pilot.id);
    }
    for (final track in tracks) {
      expect(File('assets/game/models/${track.id}.glb').existsSync(), isTrue);
      final data = jsonDecode(
        File('assets/game/tracks/${track.id}.json').readAsStringSync(),
      ) as Map<String, dynamic>;
      expect(data['id'], track.id);
    }
  });
}
