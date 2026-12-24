/// Pilotos y circuitos. El backend solo ve sus `id`, que no deben cambiar:
/// identifican los tiempos ya guardados.
class Pilot {
  const Pilot(this.id, this.name, this.color);

  final String id;
  final String name;
  final int color;
}

class Track {
  const Track(this.id, this.name, {this.playable = false});

  final String id;
  final String name;

  /// Si ya existen su modelo y sus datos en assets/game/.
  final bool playable;
}

const pilots = [
  Pilot('nilo', 'Nilo', 0xFFD32F2F),
  Pilot('bruma', 'Bruma', 0xFF1976D2),
  Pilot('tizon', 'Tizón', 0xFFF57C00),
  Pilot('copo', 'Copo', 0xFF00ACC1),
  Pilot('abeto', 'Abeto', 0xFF388E3C),
  Pilot('lumi', 'Lumi', 0xFF8E24AA),
];

const tracks = [
  Track('aldea-nevada', 'Aldea Nevada', playable: true),
  Track('bosque-abetos', 'Bosque de Abetos'),
  Track('lago-helado', 'Lago Helado'),
  Track('fabrica-juguetes', 'Fábrica de Juguetes'),
  Track('aurora-polar', 'Aurora Polar'),
];

/// Si el servidor conoce un id que esta versión no tiene, se muestra tal cual.
String pilotName(String id) =>
    pilots.where((p) => p.id == id).firstOrNull?.name ?? id;

String trackName(String id) =>
    tracks.where((t) => t.id == id).firstOrNull?.name ?? id;
