import 'package:material_ui/material_ui.dart';

import '../domain/catalog.dart';
import '../domain/lap.dart';
import 'app_controller.dart';
import 'track_picker.dart';

class LeaderboardTab extends StatelessWidget {
  const LeaderboardTab({super.key, required this.controller});

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    final rows = controller.leaderboard;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        TrackPicker(controller: controller),
        const SizedBox(height: 8),
        if (rows.isEmpty)
          const Padding(
            padding: EdgeInsets.all(32),
            child: Text(
              'Aún no hay tiempos en este circuito',
              textAlign: TextAlign.center,
            ),
          ),
        for (final (index, row) in rows.indexed)
          ListTile(
            leading: Text(
              '${index + 1}',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            title: Text(pilotName(row.pilotId)),
            subtitle: Text(
              formatLap(row.lapMs) +
                  (row.provisional ? ' · provisional, sin sincronizar' : ''),
            ),
            trailing: Text(row.provisional ? '—' : '${row.points} pts'),
          ),
        if (rows.any((row) => row.provisional))
          const Padding(
            padding: EdgeInsets.all(16),
            child: Text(
              'Los puntos son los de la última sincronización.',
              textAlign: TextAlign.center,
            ),
          ),
      ],
    );
  }
}
