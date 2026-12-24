import 'package:material_ui/material_ui.dart';

import '../data/settings.dart';
import 'app_controller.dart';

Future<void> showSettingsDialog(
  BuildContext context,
  AppController controller,
) => showDialog(context: context, builder: (_) => _SettingsDialog(controller));

class _SettingsDialog extends StatefulWidget {
  const _SettingsDialog(this.controller);

  final AppController controller;

  @override
  State<_SettingsDialog> createState() => _SettingsDialogState();
}

class _SettingsDialogState extends State<_SettingsDialog> {
  late final _url = TextEditingController(text: widget.controller.backendUrl);
  String? _error;

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    try {
      await widget.controller.changeBackendUrl(_url.text);
      if (mounted) Navigator.pop(context);
    } on InvalidUrl catch (e) {
      setState(() => _error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Ajustes'),
      content: TextField(
        controller: _url,
        keyboardType: TextInputType.url,
        autocorrect: false,
        decoration: InputDecoration(
          labelText: 'URL del servidor',
          helperText: backendUrlHint,
          helperMaxLines: 3,
          errorText: _error,
          errorMaxLines: 4,
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancelar'),
        ),
        FilledButton(onPressed: _save, child: const Text('Guardar')),
      ],
    );
  }
}
