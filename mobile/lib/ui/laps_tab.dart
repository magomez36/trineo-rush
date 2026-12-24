import 'package:material_ui/material_ui.dart';

import '../domain/catalog.dart';
import '../domain/lap.dart';
import 'app_controller.dart';

class LapsTab extends StatelessWidget {
  const LapsTab({super.key, required this.controller});

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    final laps = controller.laps;
    if (laps.isEmpty) {
      return const Center(child: Text('Todavía no registras vueltas'));
    }
    return ListView.builder(
      itemCount: laps.length,
      itemBuilder: (context, index) => _LapTile(laps[index]),
    );
  }
}

class _LapTile extends StatelessWidget {
  const _LapTile(this.lap);

  final Lap lap;

  @override
  Widget build(BuildContext context) {
    final (icon, color, label) = switch (lap.status) {
      SyncStatus.pending => (Icons.schedule, Colors.orange, 'Pendiente'),
      SyncStatus.synced => (Icons.cloud_done, Colors.green, 'Sincronizada'),
      SyncStatus.rejected => (
        Icons.block,
        Colors.red,
        'Rechazada: ${rejectReason(lap)}',
      ),
    };
    return ListTile(
      leading: Icon(icon, color: color),
      title: Text('${formatLap(lap.lapMs)} · ${pilotName(lap.pilotId)}'),
      subtitle: Text('${trackName(lap.trackId)}\n$label'),
      isThreeLine: true,
    );
  }
}

/// Texto según el código estable del servidor; si es nuevo, se usa su mensaje.
String rejectReason(Lap lap) => switch (lap.rejectCode) {
  'lap_too_fast' => 'el tiempo es demasiado bajo para ser válido',
  'duplicate_id' => 'su identificador ya pertenece a otra vuelta',
  _ => lap.rejectMessage ?? 'el servidor no dio un motivo',
};
