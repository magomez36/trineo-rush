import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import '../domain/lap.dart';
import '../domain/leaderboard.dart';
import 'api_client.dart';

/// Única fuente de datos de la interfaz. La red solo escribe aquí; las
/// pantallas nunca leen una respuesta HTTP, y por eso funcionan sin conexión.
class RaceStore {
  RaceStore(this._db);

  final Database _db;

  static Future<RaceStore> open() async =>
      openAt(databaseFactory, p.join(await getDatabasesPath(), 'trineo.db'));

  static Future<RaceStore> openAt(DatabaseFactory factory, String path) async {
    final db = await factory.openDatabase(
      path,
      options: OpenDatabaseOptions(version: 1, onCreate: _create),
    );
    return RaceStore(db);
  }

  static Future<void> _create(Database db, int version) async {
    await db.execute('''
      CREATE TABLE laps (
        seq            INTEGER PRIMARY KEY AUTOINCREMENT,
        id             TEXT NOT NULL UNIQUE,
        pilot_id       TEXT NOT NULL,
        track_id       TEXT NOT NULL,
        lap_ms         INTEGER NOT NULL,
        recorded_at    TEXT NOT NULL,
        sync_status    TEXT NOT NULL DEFAULT 'pending'
                       CHECK (sync_status IN ('pending', 'synced', 'rejected')),
        reject_code    TEXT,
        reject_message TEXT
      )''');
    await db.execute('CREATE INDEX laps_status_idx ON laps (sync_status)');
    await db.execute('''
      CREATE TABLE leaderboard (
        track_id TEXT NOT NULL,
        pilot_id TEXT NOT NULL,
        lap_ms   INTEGER NOT NULL,
        points   INTEGER NOT NULL,
        position INTEGER NOT NULL,
        PRIMARY KEY (track_id, pilot_id)
      )''');
    await db.execute('''
      CREATE TABLE sync_cursors (
        track_id    TEXT PRIMARY KEY,
        server_time TEXT NOT NULL
      )''');
  }

  Future<void> insertLap(Lap lap) => _db.insert('laps', {
    ...lap.toJson(),
    'sync_status': SyncStatus.pending.name,
  });

  /// De la más reciente a la más antigua.
  Future<List<Lap>> allLaps() async =>
      (await _db.query('laps', orderBy: 'seq DESC')).map(_lap).toList();

  /// En orden de registro, para que el servidor las reciba igual.
  Future<List<Lap>> pendingLaps({String? trackId}) async => (await _db.query(
    'laps',
    where:
        "sync_status = 'pending'${trackId == null ? '' : ' AND track_id = ?'}",
    whereArgs: [?trackId],
    orderBy: 'seq',
  )).map(_lap).toList();

  Future<void> applyResults(List<BatchResult> results) =>
      _db.transaction((txn) async {
        for (final result in results) {
          // 'error', o un estado futuro desconocido: sigue pendiente.
          if (result.status != 'synced' && result.status != 'rejected') {
            continue;
          }
          final rejected = result.status == 'rejected';
          await txn.update(
            'laps',
            {
              'sync_status': result.status,
              'reject_code': rejected ? result.code : null,
              'reject_message': rejected ? result.message : null,
            },
            // Un resultado definitivo no se sobrescribe.
            where: "id = ? AND sync_status = 'pending'",
            whereArgs: [result.id],
          );
        }
      });

  Future<List<LeaderboardRow>> leaderboard(String trackId) async {
    final rows = await _db.query(
      'leaderboard',
      where: 'track_id = ?',
      whereArgs: [trackId],
    );
    return mergeLeaderboard([
      for (final row in rows)
        OfficialEntry(
          pilotId: row['pilot_id'] as String,
          lapMs: row['lap_ms'] as int,
          points: row['points'] as int,
          position: row['position'] as int,
        ),
    ], await pendingLaps(trackId: trackId));
  }

  Future<String?> cursor(String trackId) async {
    final rows = await _db.query(
      'sync_cursors',
      where: 'track_id = ?',
      whereArgs: [trackId],
    );
    return rows.firstOrNull?['server_time'] as String?;
  }

  /// Tabla y cursor en la misma transacción: si la app muere a mitad, un cursor
  /// adelantado haría perder esos cambios para siempre.
  Future<void> applyLeaderboard(String trackId, LeaderboardUpdate update) =>
      _db.transaction((txn) async {
        if (update.changed) {
          await txn.delete(
            'leaderboard',
            where: 'track_id = ?',
            whereArgs: [trackId],
          );
          for (final e in update.entries) {
            await txn.insert('leaderboard', {
              'track_id': trackId,
              'pilot_id': e.pilotId,
              'lap_ms': e.lapMs,
              'points': e.points,
              'position': e.position,
            });
          }
        }
        await txn.insert('sync_cursors', {
          'track_id': trackId,
          'server_time': update.serverTime,
        }, conflictAlgorithm: ConflictAlgorithm.replace);
      });

  /// Al cambiar de servidor, su tabla y sus cursores ya no valen. Las vueltas
  /// propias no se tocan.
  Future<void> clearServerCache() => _db.transaction((txn) async {
    await txn.delete('leaderboard');
    await txn.delete('sync_cursors');
  });

  Future<void> close() => _db.close();

  static Lap _lap(Map<String, Object?> row) => Lap(
    id: row['id'] as String,
    pilotId: row['pilot_id'] as String,
    trackId: row['track_id'] as String,
    lapMs: row['lap_ms'] as int,
    recordedAt: row['recorded_at'] as String,
    status: SyncStatus.values.byName(row['sync_status'] as String),
    rejectCode: row['reject_code'] as String?,
    rejectMessage: row['reject_message'] as String?,
  );
}
