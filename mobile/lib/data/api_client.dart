import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../domain/lap.dart';
import '../domain/leaderboard.dart';

/// Fallo transitorio desde el punto de vista de la app: nada cambia en SQLite.
class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

  @override
  String toString() => message;
}

class BatchResult {
  const BatchResult(this.id, this.status, {this.code, this.message});

  final String id;

  /// 'synced', 'rejected' o 'error'.
  final String status;
  final String? code;
  final String? message;
}

class LeaderboardUpdate {
  const LeaderboardUpdate({
    required this.serverTime,
    required this.changed,
    required this.entries,
  });

  /// Texto sin interpretar: es el cursor y debe volver idéntico al servidor.
  final String serverTime;
  final bool changed;
  final List<OfficialEntry> entries;
}

class ApiClient {
  ApiClient(
    this.baseUrl,
    this._client, {
    this.timeout = const Duration(seconds: 10),
  });

  final String baseUrl;
  final http.Client _client;
  final Duration timeout;

  Future<List<BatchResult>> syncBatch(List<Lap> laps) => _guard(() async {
    final response = await _client
        .post(
          Uri.parse('$baseUrl/sync/batch'),
          headers: {'content-type': 'application/json'},
          body: jsonEncode({
            'laps': [for (final lap in laps) lap.toJson()],
          }),
        )
        .timeout(timeout);
    final results = _decode(response)['results'] as List;
    return [
      for (final r in results.cast<Map<String, dynamic>>())
        BatchResult(
          r['id'] as String,
          r['status'] as String,
          code: r['code'] as String?,
          message: r['message'] as String?,
        ),
    ];
  });

  Future<LeaderboardUpdate> leaderboard(
    String trackId, {
    String? updatedAfter,
  }) => _guard(() async {
    final uri = Uri.parse('$baseUrl/leaderboard').replace(
      queryParameters: {'track_id': trackId, 'updated_after': ?updatedAfter},
    );
    final body = _decode(await _client.get(uri).timeout(timeout));
    return LeaderboardUpdate(
      serverTime: body['server_time'] as String,
      changed: body['changed'] as bool,
      entries: [
        for (final e in (body['entries'] as List).cast<Map<String, dynamic>>())
          OfficialEntry(
            pilotId: e['pilot_id'] as String,
            lapMs: e['lap_ms'] as int,
            points: e['points'] as int,
            position: e['position'] as int,
          ),
      ],
    );
  });

  Map<String, dynamic> _decode(http.Response response) {
    if (response.statusCode != 200) {
      throw ApiException('El servidor respondió ${response.statusCode}');
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  Future<T> _guard<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw const ApiException('El servidor no respondió a tiempo');
    } on FormatException {
      throw const ApiException('Respuesta no reconocida; revisa la URL');
    } on TypeError {
      // JSON válido pero con otra forma: la URL apunta a otro servicio.
      throw const ApiException('Respuesta no reconocida; revisa la URL');
    } on Exception {
      // SocketException, TLS o ClientException.
      throw ApiException('Sin conexión con $baseUrl');
    }
  }
}
