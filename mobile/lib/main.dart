import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'data/race_store.dart';
import 'data/settings.dart';
import 'game/game_page.dart';
import 'ui/app_controller.dart';
import 'ui/home_page.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setPreferredOrientations(menuOrientations);
  final controller = AppController(
    store: await RaceStore.open(),
    settings: Settings(await SharedPreferences.getInstance()),
  );
  await controller.reload();
  runApp(TrineoRushApp(controller: controller));
}

class TrineoRushApp extends StatelessWidget {
  const TrineoRushApp({super.key, required this.controller});

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Trineo Rush',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFB71C1C)),
      ),
      home: HomePage(controller: controller),
    );
  }
}
