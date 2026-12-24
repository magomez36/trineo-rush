import 'package:material_ui/material_ui.dart';

import '../domain/catalog.dart';
import 'app_controller.dart';

class TrackPicker extends StatelessWidget {
  const TrackPicker({super.key, required this.controller, this.enabled = true});

  final AppController controller;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      children: [
        for (final track in tracks)
          ChoiceChip(
            label: Text(track.name),
            selected: controller.track == track,
            onSelected: enabled ? (_) => controller.selectTrack(track) : null,
          ),
      ],
    );
  }
}
