import 'dart:convert';

/// Mensajes que el juego envía a la app. Ver game/src/bridge.js.
sealed class GameMessage {
  const GameMessage();

  /// `null` si no se reconoce: el WebView no debe poder tumbar la app.
  static GameMessage? parse(String text) {
    try {
      return switch (jsonDecode(text)) {
        {'type': 'lap', 'lapMs': final int ms} when ms > 0 => LapFinished(ms),
        {'type': 'exit'} => const ExitRequested(),
        _ => null,
      };
    } on FormatException {
      return null;
    }
  }
}

class LapFinished extends GameMessage {
  const LapFinished(this.lapMs);

  final int lapMs;
}

class ExitRequested extends GameMessage {
  const ExitRequested();
}
