import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import '../domain/catalog.dart';
import '../domain/lap.dart';
import 'app_controller.dart';
import 'track_picker.dart';

class RaceTab extends StatefulWidget {
  const RaceTab({super.key, required this.controller});

  final AppController controller;

  @override
  State<RaceTab> createState() => _RaceTabState();
}

class _RaceTabState extends State<RaceTab> with AutomaticKeepAliveClientMixin {
  // Monótono: cambiar la hora del celular no altera el tiempo.
  final _stopwatch = Stopwatch();
  Timer? _ticker;

  // Conserva el cronómetro al pasar a otra pestaña.
  @override
  bool get wantKeepAlive => true;

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  void _start() {
    setState(() {
      _stopwatch
        ..reset()
        ..start();
    });
    _ticker = Timer.periodic(
      const Duration(milliseconds: 50),
      (_) => setState(() {}),
    );
  }

  void _stop() {
    _ticker?.cancel();
    setState(_stopwatch.stop);
  }

  Future<void> _finish() async {
    _stop();
    await _save(_stopwatch.elapsedMilliseconds);
  }

  Future<void> _save(int lapMs) async {
    final messenger = ScaffoldMessenger.of(context);
    await widget.controller.recordLap(lapMs);
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(content: Text('Vuelta guardada: ${formatLap(lapMs)}')),
      );
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final controller = widget.controller;
    final running = _stopwatch.isRunning;
    final text = Theme.of(context).textTheme;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text('Piloto', style: text.titleMedium),
        Wrap(
          spacing: 8,
          children: [
            for (final pilot in pilots)
              ChoiceChip(
                avatar: CircleAvatar(backgroundColor: Color(pilot.color)),
                showCheckmark: false,
                label: Text(pilot.name),
                selected: controller.pilot == pilot,
                // Bloqueado al correr: la vuelta es de quien la empezó.
                onSelected: running
                    ? null
                    : (_) => controller.selectPilot(pilot),
              ),
          ],
        ),
        const SizedBox(height: 16),
        Text('Circuito', style: text.titleMedium),
        TrackPicker(controller: controller, enabled: !running),
        const SizedBox(height: 24),
        Text(
          formatLap(_stopwatch.elapsedMilliseconds),
          textAlign: TextAlign.center,
          style: text.displayMedium,
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: running ? _finish : _start,
          icon: Icon(running ? Icons.flag : Icons.play_arrow),
          label: Text(running ? 'Registrar vuelta' : 'Iniciar vuelta'),
        ),
        if (running)
          TextButton(onPressed: _stop, child: const Text('Cancelar')),
        if (kDebugMode && !running) ...[
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: () => _save(39000),
            icon: const Icon(Icons.bug_report),
            label: const Text('Prueba: vuelta de 39000 ms'),
          ),
        ],
      ],
    );
  }
}
