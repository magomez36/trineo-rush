import '../data/api_client.dart';
import '../data/race_store.dart';
import 'catalog.dart';

class SyncReport {
  const SyncReport({
    this.synced = 0,
    this.rejected = 0,
    this.stillPending = 0,
    this.error,
  });

  final int synced;
  final int rejected;
  final int stillPending;

  /// Fallo de red o del servidor. Lo ya confirmado antes del fallo se conserva.
  final String? error;
}

class SyncService {
  SyncService(this._store);

  /// Máximo que acepta POST /sync/batch.
  static const batchSize = 200;

  final RaceStore _store;

  /// Envía las pendientes y luego descarga las tablas.
  ///
  /// Es seguro repetirla o interrumpirla: una vuelta solo deja de estar
  /// pendiente cuando el servidor responde por ella, y si esa respuesta se
  /// pierde, el reenvío lleva el mismo UUID y el servidor no la duplica.
  Future<SyncReport> sync(ApiClient api) async {
    var synced = 0;
    var rejected = 0;
    String? error;

    try {
      // Una sola lectura: las que respondan 'error' esperan a la próxima
      // sincronización en vez de reintentarse aquí sin fin.
      final pending = await _store.pendingLaps();
      for (var start = 0; start < pending.length; start += batchSize) {
        final batch = pending.skip(start).take(batchSize).toList();
        final results = await api.syncBatch(batch);
        await _store.applyResults(results);
        synced += results.where((r) => r.status == 'synced').length;
        rejected += results.where((r) => r.status == 'rejected').length;
      }
      // Después de enviar, para que la tabla ya incluya lo recién aceptado.
      for (final track in tracks) {
        final update = await api.leaderboard(
          track.id,
          updatedAfter: await _store.cursor(track.id),
        );
        await _store.applyLeaderboard(track.id, update);
      }
    } on ApiException catch (e) {
      error = e.message;
    }

    return SyncReport(
      synced: synced,
      rejected: rejected,
      stillPending: (await _store.pendingLaps()).length,
      error: error,
    );
  }
}
