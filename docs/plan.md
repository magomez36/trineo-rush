# Trineo Rush: plan y árbol de carpetas (fase 1)

## Decisiones que conviene revisar
- **Idempotencia:** mismo UUID y mismos datos devuelve el resultado original y la app marca `synced`. Mismo UUID con datos distintos se rechaza (409 en `/laps`, `rejected` en el lote).
- **Lote:** cada vuelta se procesa por separado; una inválida no tumba las demás. Si falla la red o el servidor, siguen `pending`.
- **Regla de 40000 ms:** es estricta (40000 se rechaza) y solo vive en `business/`. La app guarda todo y el servidor decide. Los circuitos se diseñan para durar más de 40 s.
- **Leaderboard incremental:** un nuevo mejor tiempo puede cambiar los puntos de otros. Si el circuito cambió desde `updated_after`, se devuelve su tabla completa; si no, vacía. Incluye `server_time`, que la app guarda como próximo cursor.
- **Empates:** gana quien registró antes en el servidor. Del puesto 11 en adelante, 0 puntos.
- **Piloto = personaje:** sin cuentas ni apodos; dos celulares con el mismo piloto comparten puesto. Con 6 pilotos, los puntos llegan hasta 8.
- **Leaderboard en la app:** lee de SQLite y mezcla la última tabla descargada con las vueltas locales `pending`, marcadas como provisionales.
- **WebView:** los módulos JS y los `.glb` fallan con `file://`; Flutter los servirá desde un servidor local en `127.0.0.1`, sin internet.
- **Controles:** joystick, acelerar y frenar van dentro del WebView. Al cruzar la meta, la vuelta se guarda sola; en la fase 3 el botón usa un cronómetro.
- **Tiempo inválido para la demo:** botón de vuelta de 39000 ms, visible solo en modo debug.
- **HTTP sin cifrar:** en debug se permite hacia tu backend. En release solo hacia `127.0.0.1`, para cargar el juego del WebView; el backend exige HTTPS.

## Árbol
```
backend/
  Cargo.toml  Dockerfile  docker-compose.yml  .env.example
  migrations/                  tabla laps e índices
  src/main.rs                  conecta las tres capas
  src/presentation/            rutas, DTO, errores HTTP
  src/business/                modelos, RaceService, RaceRepository, pruebas
  src/persistence/             PgRaceRepository
mobile/
  android/  ios/  test/
  lib/data/                    SQLite, cliente HTTP, repositorio
  lib/domain/                  modelos, sincronización
  lib/ui/                      selector, carrera, leaderboard, ajustes
  lib/game/                    WebView, servidor local, puente JS
  assets/game/                 bundle generado y models/*.glb
game/                          fuente Three.js, física y controles (esbuild)
assets-src/                    .blend y scripts de Blender
docs/                          plan.md, guion-demo.md, validacion-tiendas.md
README.md  arquitectura.md
```

## Fases y cómo se prueban
- **2. Backend:** `cargo test` sin PostgreSQL, incluida una prueba que falla si `business/` importa axum o sqlx, y pruebas de puntos con 11 pilotos (puestos 1 al 10 y el 11 con 0); luego Docker Compose y `curl` a los 3 endpoints.
- **3. App sin 3D:** guardar en modo avión, reiniciar, sincronizar y ver `synced` y `rejected`. Pruebas con `flutter test`.
- **4. Jugable:** un trineo y un circuito, con checkpoints para que no valgan los atajos, en el emulador y en tu celular. Se prueba también un APK release.
- **5. Contenido:** 6 pilotos y 5 circuitos: Aldea Nevada, Bosque de Abetos, Lago Helado, Fábrica de Juguetes y Aurora Polar.
- **6. Documentación:** README, diagramas Mermaid y guion ejecutado de principio a fin.
- **7. Tiendas:** leo el script antes de correrlo, escaneo `mobile/`, corrijo los críticos y documento el resto. No instalo su hook.

## Estado de tu equipo
- Listos: Rust, Flutter, SDK de Android y Blender 5.3.1 conectado. Hay un emulador creado, pero apagado.
- Docker Desktop está apagado; hay que abrirlo para la fase 2.
- Un PostgreSQL local ya usa el puerto 5432, así que el de Compose saldrá por el 5433.
- `ios/` se genera, pero no se puede compilar en Windows.
- El repositorio es público: nada de secretos ni IP personales. Commits y push van directo a `main`.

## Al aprobar
- Guardo este plan en `docs/plan.md`, hago commit y push de la fase 1 y sigo con la fase 2; me detengo al terminarla.
