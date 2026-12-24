import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// 10.0.2.2 es la computadora vista desde el emulador de Android. En release no
/// hay valor por defecto: el backend debe usar HTTPS.
const defaultBackendUrl = kReleaseMode ? '' : 'http://10.0.2.2:8090';

/// Ejemplos válidos para la versión instalada.
const backendUrlHint = kReleaseMode
    ? 'Ejemplo: https://trineo.ejemplo.com'
    : 'Emulador: http://10.0.2.2:8090\n'
          'Celular: http://IP-de-tu-computadora:8090';

class InvalidUrl implements Exception {
  const InvalidUrl(this.message);

  final String message;
}

/// Devuelve la URL lista para usar, o lanza [InvalidUrl].
String normalizeBackendUrl(String input, {bool requireHttps = kReleaseMode}) {
  final text = input.trim().replaceFirst(RegExp(r'/+$'), '');
  final uri = Uri.tryParse(text);
  if (uri == null ||
      !(uri.isScheme('http') || uri.isScheme('https')) ||
      uri.host.isEmpty ||
      uri.hasQuery ||
      uri.hasFragment) {
    throw const InvalidUrl('La URL no es válida. $backendUrlHint');
  }
  if (requireHttps && !uri.isScheme('https')) {
    throw const InvalidUrl('Esta versión solo admite servidores https://');
  }
  return text;
}

class Settings {
  Settings(this._prefs);

  static const _urlKey = 'backend_url';

  final SharedPreferences _prefs;

  String get backendUrl => _prefs.getString(_urlKey) ?? defaultBackendUrl;

  Future<void> setBackendUrl(String url) => _prefs.setString(_urlKey, url);
}
