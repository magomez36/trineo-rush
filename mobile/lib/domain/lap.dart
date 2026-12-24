enum SyncStatus { pending, synced, rejected }

class Lap {
  const Lap({
    required this.id,
    required this.pilotId,
    required this.trackId,
    required this.lapMs,
    required this.recordedAt,
    this.status = SyncStatus.pending,
    this.rejectCode,
    this.rejectMessage,
  });

  final String id;
  final String pilotId;
  final String trackId;
  final int lapMs;

  /// ISO-8601 en UTC. Se guarda como texto para reenviarlo idéntico: el
  /// servidor compara los datos para distinguir un reintento de un duplicado.
  final String recordedAt;
  final SyncStatus status;
  final String? rejectCode;
  final String? rejectMessage;

  Map<String, Object?> toJson() => {
    'id': id,
    'pilot_id': pilotId,
    'track_id': trackId,
    'lap_ms': lapMs,
    'recorded_at': recordedAt,
  };
}

String formatLap(int ms) {
  final minutes = ms ~/ 60000;
  final seconds = (ms ~/ 1000 % 60).toString().padLeft(2, '0');
  final millis = (ms % 1000).toString().padLeft(3, '0');
  return '$minutes:$seconds.$millis';
}
