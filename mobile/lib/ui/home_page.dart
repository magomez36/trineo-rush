import 'package:material_ui/material_ui.dart';

import '../domain/sync_service.dart';
import 'app_controller.dart';
import 'laps_tab.dart';
import 'leaderboard_tab.dart';
import 'race_tab.dart';
import 'settings_dialog.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.controller});

  final AppController controller;

  Future<void> _sync(BuildContext context) async {
    final messenger = ScaffoldMessenger.of(context);
    final report = await controller.sync();
    if (report == null) return;
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(describeReport(report))));
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) => DefaultTabController(
        length: 3,
        child: Scaffold(
          appBar: AppBar(
            title: const Text('Trineo Rush'),
            actions: [
              IconButton(
                tooltip: 'Ajustes',
                icon: const Icon(Icons.settings),
                // Cambiar de servidor a mitad mezclaría datos de los dos.
                onPressed: controller.syncing
                    ? null
                    : () => showSettingsDialog(context, controller),
              ),
            ],
            bottom: const TabBar(
              tabs: [
                Tab(text: 'Carrera'),
                Tab(text: 'Tabla'),
                Tab(text: 'Vueltas'),
              ],
            ),
          ),
          body: TabBarView(
            children: [
              RaceTab(controller: controller),
              LeaderboardTab(controller: controller),
              LapsTab(controller: controller),
            ],
          ),
          bottomNavigationBar: SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: FilledButton.tonalIcon(
                onPressed: controller.syncing ? null : () => _sync(context),
                icon: controller.syncing
                    ? const SizedBox.square(
                        dimension: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.sync),
                label: Text('Sincronizar (${controller.pendingCount})'),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

String describeReport(SyncReport report) {
  final parts = [
    if (report.synced > 0) 'Sincronizadas: ${report.synced}',
    if (report.rejected > 0) 'Rechazadas: ${report.rejected}',
    if (report.stillPending > 0) 'Pendientes: ${report.stillPending}',
    ?report.error,
  ];
  return parts.isEmpty ? 'Todo está al día' : parts.join(' · ');
}
