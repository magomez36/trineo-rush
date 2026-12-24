import 'lap.dart';

/// Fila calculada por el servidor y guardada en SQLite.
class OfficialEntry {
  const OfficialEntry({
    required this.pilotId,
    required this.lapMs,
    required this.points,
    required this.position,
  });

  final String pilotId;
  final int lapMs;
  final int points;
  final int position;
}

class LeaderboardRow {
  const LeaderboardRow({
    required this.pilotId,
    required this.lapMs,
    required this.points,
  });

  final String pilotId;
  final int lapMs;

  /// `null` en una fila provisional: los puntos los decide solo el servidor, y
  /// copiar aquí la tabla de puntos permitiría que ambas se contradigan.
  final int? points;

  bool get provisional => points == null;
}

/// Combina la última tabla descargada con las vueltas locales pendientes, para
/// que el jugador vea su tiempo aunque no tenga conexión.
List<LeaderboardRow> mergeLeaderboard(
  List<OfficialEntry> official,
  List<Lap> pending,
) {
  // Partir del orden oficial conserva los desempates del servidor.
  final entries = [...official]
    ..sort((a, b) => a.position.compareTo(b.position));
  final best = {
    for (final e in entries)
      e.pilotId: LeaderboardRow(
        pilotId: e.pilotId,
        lapMs: e.lapMs,
        points: e.points,
      ),
  };
  for (final lap in pending) {
    final current = best[lap.pilotId];
    if (current == null || lap.lapMs < current.lapMs) {
      // Quitar y volver a poner: en un empate va detrás de lo ya registrado.
      best.remove(lap.pilotId);
      best[lap.pilotId] = LeaderboardRow(
        pilotId: lap.pilotId,
        lapMs: lap.lapMs,
        points: null,
      );
    }
  }
  // List.sort no es estable; el índice original resuelve los empates.
  final rows = best.values.indexed.toList()
    ..sort((a, b) {
      final byTime = a.$2.lapMs.compareTo(b.$2.lapMs);
      return byTime != 0 ? byTime : a.$1.compareTo(b.$1);
    });
  return [for (final (_, row) in rows) row];
}
