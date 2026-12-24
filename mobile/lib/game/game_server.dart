import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

/// Sirve assets/game/ al WebView desde el propio teléfono.
///
/// Con `file://` el navegador bloquea fetch, y sin fetch no se cargan los .glb.
/// Escucha solo en 127.0.0.1, así que nadie más en la red puede alcanzarlo, y
/// funciona igual en modo avión.
class GameServer {
  GameServer._(this._server, this._load);

  static const _types = {
    'html': 'text/html; charset=utf-8',
    'js': 'text/javascript; charset=utf-8',
    'css': 'text/css; charset=utf-8',
    'json': 'application/json; charset=utf-8',
    'glb': 'model/gltf-binary',
  };

  final HttpServer _server;
  final Future<ByteData> Function(String key) _load;

  static Future<GameServer> start({
    Future<ByteData> Function(String key)? load,
  }) async {
    // Puerto 0: el sistema elige uno libre.
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    final game = GameServer._(server, load ?? rootBundle.load);
    server.listen(game._handle);
    return game;
  }

  Uri url(Map<String, String> query) => Uri(
    scheme: 'http',
    host: '127.0.0.1',
    port: _server.port,
    path: '/index.html',
    queryParameters: query,
  );

  bool owns(Uri uri) =>
      uri.isScheme('http') &&
      uri.host == '127.0.0.1' &&
      uri.port == _server.port;

  Future<void> close() => _server.close(force: true);

  Future<void> _handle(HttpRequest request) async {
    final response = request.response;
    try {
      final path = request.uri.pathSegments.join('/');
      final type = _types[path.split('.').last];
      if (request.method != 'GET' || type == null || path.contains('..')) {
        response.statusCode = HttpStatus.notFound;
      } else {
        final data = await _load('assets/game/$path');
        response.headers
          ..set(HttpHeaders.contentTypeHeader, type)
          // Tras actualizar la app no debe quedar una versión anterior.
          ..set(HttpHeaders.cacheControlHeader, 'no-store')
          ..contentLength = data.lengthInBytes;
        response.add(
          data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
        );
      }
    } on FlutterError {
      // rootBundle lanza FlutterError si el archivo no existe.
      response.statusCode = HttpStatus.notFound;
    }
    try {
      await response.close();
    } on Exception {
      // El WebView se cerró a mitad de la descarga.
    }
  }
}
