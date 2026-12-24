import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import '../domain/catalog.dart';
import '../domain/lap.dart';
import '../game/game_page.dart';
import 'app_controller.dart';
import 'track_picker.dart';

class RaceTab extends StatelessWidget {
  const RaceTab({super.key, required this.controller});

  final AppController controller;

  void _race(BuildContext context) {
    Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => GamePage(
          pilot: controller.pilot,
          track: controller.track,
          onLap: controller.recordLap,
        ),
      ),
    );
  }

  Future<void> _saveInvalidLap(BuildContext context) async {
    const lapMs = 39000;
    final messenger = ScaffoldMessenger.of(context);
    await controller.recordLap(lapMs);
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(content: Text('Vuelta guardada: ${formatLap(lapMs)}')),
      );
  }

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final playable = controller.track.playable;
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
                onSelected: (_) => controller.selectPilot(pilot),
              ),
          ],
        ),
        const SizedBox(height: 16),
        Text('Circuito', style: text.titleMedium),
        TrackPicker(controller: controller),
        const SizedBox(height: 24),
        FilledButton.icon(
          onPressed: playable ? () => _race(context) : null,
          icon: const Icon(Icons.flag),
          label: const Text('Iniciar / Registrar vuelta'),
        ),
        const SizedBox(height: 8),
        Text(
          playable
              ? 'La vuelta se guarda sola al cruzar la meta.'
              : 'Este circuito todavía no está disponible.',
          textAlign: TextAlign.center,
        ),
        if (kDebugMode) ...[
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: () => _saveInvalidLap(context),
            icon: const Icon(Icons.bug_report),
            label: const Text('Prueba: vuelta de 39000 ms'),
          ),
        ],
      ],
    );
  }
}
