import 'package:flutter_test/flutter_test.dart';
import 'package:trineo_rush/data/settings.dart';
import 'package:trineo_rush/domain/lap.dart';
import 'package:trineo_rush/domain/leaderboard.dart';

Lap pending(String pilot, int ms) => Lap(
  id: '$pilot-$ms',
  pilotId: pilot,
  trackId: 't',
  lapMs: ms,
  recordedAt: '',
);

void main() {
  const official = [
    OfficialEntry(pilotId: 'zorro', lapMs: 50000, points: 25, position: 1),
    OfficialEntry(pilotId: 'alce', lapMs: 50000, points: 18, position: 2),
  ];

  test('una pendiente mejor reemplaza la fila oficial como provisional', () {
    final rows = mergeLeaderboard(official, [
      pending('alce', 60000),
      pending('alce', 45000),
    ]);
    expect(
      [for (final r in rows) (r.pilotId, r.lapMs, r.points)],
      [('alce', 45000, null), ('zorro', 50000, 25)],
    );
  });

  test('una pendiente peor no cambia nada y los empates se conservan', () {
    final rows = mergeLeaderboard(official.reversed.toList(), [
      pending('zorro', 60000),
      pending('nuevo', 50000),
    ]);
    expect([for (final r in rows) r.pilotId], ['zorro', 'alce', 'nuevo']);
  });

  test('formato del tiempo', () {
    expect(formatLap(39000), '0:39.000');
    expect(formatLap(65007), '1:05.007');
  });

  test('la URL se normaliza y release exige HTTPS', () {
    expect(
      normalizeBackendUrl(' http://192.168.1.20:8090/ ', requireHttps: false),
      'http://192.168.1.20:8090',
    );
    expect(
      normalizeBackendUrl('https://ejemplo.com', requireHttps: true),
      'https://ejemplo.com',
    );
    for (final (url, https) in [
      ('http://192.168.1.20:8090', true),
      ('192.168.1.20:8090', false),
      ('ftp://x', false),
      ('', false),
    ]) {
      expect(
        () => normalizeBackendUrl(url, requireHttps: https),
        throwsA(isA<InvalidUrl>()),
        reason: url,
      );
    }
  });
}
