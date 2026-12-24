import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../domain/catalog.dart';
import 'game_message.dart';
import 'game_server.dart';

/// El menú es vertical; solo la carrera gira a horizontal.
const menuOrientations = [DeviceOrientation.portraitUp];

/// Carrera a pantalla completa. El juego mide el tiempo; esta página lo guarda
/// con [onLap] y confirma al juego solo cuando ya está en SQLite.
class GamePage extends StatefulWidget {
  const GamePage({
    super.key,
    required this.pilot,
    required this.track,
    required this.onLap,
  });

  final Pilot pilot;
  final Track track;
  final Future<void> Function(int lapMs) onLap;

  @override
  State<GamePage> createState() => _GamePageState();
}

class _GamePageState extends State<GamePage> {
  GameServer? _server;
  WebViewController? _web;
  String? _error;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    SystemChrome.setPreferredOrientations([
      DeviceOrientation.landscapeLeft,
      DeviceOrientation.landscapeRight,
    ]);
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
    _open();
  }

  @override
  void dispose() {
    _server?.close();
    SystemChrome.setPreferredOrientations(menuOrientations);
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);
    super.dispose();
  }

  Future<void> _open() async {
    try {
      final server = await GameServer.start();
      if (!mounted) {
        await server.close();
        return;
      }
      _server = server;

      final web = WebViewController();
      await web.setJavaScriptMode(JavaScriptMode.unrestricted);
      await web.setBackgroundColor(const Color(0xFF26364F));
      await web.setNavigationDelegate(
        NavigationDelegate(
          // El WebView es solo para el juego: nunca sale a internet.
          onNavigationRequest: (request) => server.owns(Uri.parse(request.url))
              ? NavigationDecision.navigate
              : NavigationDecision.prevent,
          onWebResourceError: (error) {
            if (error.isForMainFrame ?? false) _fail(error.description);
          },
        ),
      );
      await web.addJavaScriptChannel(
        'TrineoApp',
        onMessageReceived: (message) => _onMessage(message.message),
      );
      final color = widget.pilot.color & 0xFFFFFF;
      await web.loadRequest(
        server.url({
          'track': widget.track.id,
          'pilot': widget.pilot.id,
          'color': color.toRadixString(16).padLeft(6, '0'),
        }),
      );
      if (mounted) setState(() => _web = web);
    } on Exception catch (e) {
      _fail('$e');
    }
  }

  void _fail(String message) {
    if (mounted) setState(() => _error = message);
  }

  Future<void> _onMessage(String text) async {
    switch (GameMessage.parse(text)) {
      case LapFinished(:final lapMs) when !_saving:
        _saving = true;
        var saved = false;
        try {
          await widget.onLap(lapMs);
          saved = true;
        } on Exception catch (e) {
          debugPrint('No se pudo guardar la vuelta: $e');
        } finally {
          _saving = false;
        }
        if (mounted) await _web?.runJavaScript('onLapSaved($saved)');
      case ExitRequested() when mounted:
        Navigator.pop(context);
      default:
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF26364F),
      body: switch ((_error, _web)) {
        (final error?, _) => Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            spacing: 16,
            children: [
              Text(
                'No se pudo abrir el juego\n$error',
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('Volver'),
              ),
            ],
          ),
        ),
        (_, final web?) => WebViewWidget(controller: web),
        _ => const Center(child: CircularProgressIndicator()),
      },
    );
  }
}
