import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:uuid/uuid.dart';

import '../data/api_client.dart';
import '../data/race_store.dart';
import '../data/settings.dart';
import '../domain/catalog.dart';
import '../domain/lap.dart';
import '../domain/leaderboard.dart';
import '../domain/sync_service.dart';

/// Estado de la interfaz. Todo lo que muestra sale de SQLite.
class AppController extends ChangeNotifier {
  AppController({
    required this._store,
    required this._settings,
    http.Client? client,
  }) : _client = client ?? http.Client(),
       _sync = SyncService(_store);

  final RaceStore _store;
  final Settings _settings;
  final http.Client _client;
  final SyncService _sync;

  Pilot pilot = pilots.first;
  Track track = tracks.first;
  List<Lap> laps = const [];
  List<LeaderboardRow> leaderboard = const [];
  bool syncing = false;

  String get backendUrl => _settings.backendUrl;
  int get pendingCount =>
      laps.where((lap) => lap.status == SyncStatus.pending).length;

  Future<void> reload() async {
    final trackId = track.id;
    final newLaps = await _store.allLaps();
    final newBoard = await _store.leaderboard(trackId);
    laps = newLaps;
    // Si el usuario cambió de circuito mientras tanto, esta tabla ya no aplica.
    if (trackId == track.id) leaderboard = newBoard;
    notifyListeners();
  }

  void selectPilot(Pilot value) {
    pilot = value;
    notifyListeners();
  }

  Future<void> selectTrack(Track value) async {
    track = value;
    leaderboard = const [];
    notifyListeners();
    await reload();
  }

  /// Guarda la vuelta antes de cualquier otra cosa. No valida el tiempo: el
  /// mínimo es una regla del servidor, y aquí solo se vería su respuesta.
  Future<void> recordLap(int lapMs) async {
    await _store.insertLap(
      Lap(
        id: const Uuid().v4(),
        pilotId: pilot.id,
        trackId: track.id,
        lapMs: lapMs,
        recordedAt: DateTime.now().toUtc().toIso8601String(),
      ),
    );
    await reload();
  }

  /// `null` si ya había una sincronización en curso.
  Future<SyncReport?> sync() async {
    if (syncing) return null;
    if (backendUrl.isEmpty) {
      return SyncReport(
        stillPending: pendingCount,
        error: 'Configura la URL del servidor en Ajustes',
      );
    }
    syncing = true;
    notifyListeners();
    try {
      return await _sync.sync(ApiClient(backendUrl, _client));
    } finally {
      syncing = false;
      await reload();
    }
  }

  /// Lanza [InvalidUrl] si no es válida.
  Future<void> changeBackendUrl(String input) async {
    final url = normalizeBackendUrl(input);
    if (url == backendUrl) return;
    // Primero la caché: si la app muere entre ambos pasos, el servidor anterior
    // se vuelve a descargar completo y nada queda mezclado.
    await _store.clearServerCache();
    await _settings.setBackendUrl(url);
    await reload();
  }
}
