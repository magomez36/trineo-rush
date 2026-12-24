# Trineo Rush

![Icono de Trineo Rush](docs/img/icono.png)

Juego navideño de trineos en 3D para Android que funciona sin conexión, con un
backend en Rust que valida los tiempos y reparte los puntos.

**Se corre contra el reloj.** En la pista vas solo: no hay rivales controlados
por el juego. La competencia está en la **tabla** de cada circuito, donde se
comparan los mejores tiempos de los seis pilotos.

- 6 pilotos y 5 circuitos originales, hechos en Blender.
- Cada vuelta se guarda al instante en el celular (SQLite) y se envía cuando
  pulsas **Sincronizar**. Repetir el envío nunca la duplica.
- El servidor rechaza las vueltas de 40000 ms o menos y calcula los puntos:
  25, 18, 15, 12, 10, 8, 6, 4, 2 y 1.

| Menú | Vueltas | Tabla |
|---|---|---|
| ![Menú con pilotos y circuitos](docs/img/menu.jpg) | ![Vueltas sincronizadas y rechazada](docs/img/vueltas.jpg) | ![Tabla con puntos](docs/img/tabla.jpg) |

![Carrera en cuatro circuitos](docs/img/circuitos.jpg)

![Los seis pilotos, de frente y de espaldas](docs/img/pilotos.jpg)

Más información: [arquitectura](arquitectura.md) · [guion de la demo](docs/guion-demo.md) · [validación para tiendas](docs/validacion-tiendas.md) · [plan](docs/plan.md)

## Requisitos

| Para | Necesitas | Versión probada |
|---|---|---|
| Backend | Docker con Compose | Docker 29.10, Compose 5.8 |
| App | Flutter y Android Studio (SDK de Android) | Flutter 3.50.4, Dart 3.14.4 |
| Pruebas del backend | Rust | 1.100 |
| Cambiar el juego (opcional) | Node.js | 26.5 |
| Cambiar los modelos (opcional) | Blender | 5.3.1 |

`flutter doctor` debe mostrar en verde **Flutter** y **Android toolchain**. El
juego y los modelos ya vienen generados en `mobile/assets/game/`: para ejecutar
la app no hacen falta Node ni Blender.

Los comandos son para PowerShell. En macOS o Linux solo cambian `Copy-Item`
(`cp`), `Invoke-RestMethod` (`curl`) y las rutas con `\`.

## Instalación desde cero

```powershell
git clone https://github.com/magomez36/trineo-rush.git
cd trineo-rush
Copy-Item backend/.env.example backend/.env
```

Abre `backend/.env` y cambia `POSTGRES_PASSWORD` por una contraseña de letras y
números. Ese archivo no se sube a Git.

### 1. Backend

Con Docker abierto:

```powershell
cd backend
docker compose up -d --build --wait
Invoke-RestMethod http://localhost:8090/health
```

Debe responder `ok`. La primera vez tarda varios minutos porque compila Rust.
Las tablas se crean solas.

| Acción | Comando, dentro de `backend/` |
|---|---|
| Ver los registros | `docker compose logs -f api` |
| Detenerlo y conservar los datos | `docker compose stop` |
| **Borrar** también los datos | `docker compose down -v` |

### 2. App en el emulador

Crea un dispositivo en Android Studio (*Device Manager*) y luego:

```powershell
flutter emulators                      # muestra los id disponibles
flutter emulators --launch ID_DEL_EMULADOR
cd mobile                              # desde la raíz del repositorio
flutter pub get
flutter run
```

En el emulador la app ya apunta a `http://10.0.2.2:8090`, que es tu computadora.

### 3. App en un celular Android

1. Activa las **opciones de desarrollador** y la **depuración USB**.
2. Conéctalo por USB y acepta el aviso del celular.
3. Dentro de `mobile`, ejecuta `flutter run`. Si hay varios dispositivos,
   `flutter devices` muestra el id para usar `flutter run -d ID`.
4. En la app abre **Ajustes** (el engranaje) y escribe la URL del servidor:

| Conexión | URL | Antes |
|---|---|---|
| Misma red wifi | `http://IP-DE-TU-COMPUTADORA:8090` | Mira la IP con `ipconfig` |
| Solo el cable USB | `http://127.0.0.1:8090` | `adb reverse tcp:8090 tcp:8090` |

`adb` está en `%LOCALAPPDATA%\Android\Sdk\platform-tools`.

### 4. APK release

```powershell
cd mobile
flutter build apk --release
```

Queda en `build/app/outputs/flutter-apk/app-release.apk`. Esta versión **solo
acepta un servidor `https://`**; contra el backend local usa `flutter run`. Está
firmada con la clave de depuración: sirve para instalarla, no para publicarla.

### iOS

La carpeta `mobile/ios` está incluida, pero **no se ha compilado ni probado**:
hace falta una Mac con Xcode.

## Pruebas

```powershell
cd backend
cargo test                 # no necesita PostgreSQL ni Docker

cd ../mobile
flutter analyze
flutter test

cd ../game
npm ci
npm test                   # física y duración mínima de cada circuito
```

Dos pruebas del backend sí usan PostgreSQL y por eso se omiten por defecto. Con
Docker encendido, dentro de `backend/`:

```powershell
$clave = (Select-String '^POSTGRES_PASSWORD=(.+)$' .env).Matches[0].Groups[1].Value
$env:TEST_DATABASE_URL = "postgres://trineo:$clave@localhost:5433/trineo"
cargo test -- --ignored
```

## API

| Ruta | Qué hace |
|---|---|
| `POST /laps` | Registra una vuelta: 201 si es nueva, 200 si es un reintento, 409 si el UUID ya existe con otros datos, 422 si incumple una regla |
| `POST /sync/batch` | Hasta 200 vueltas; responde `synced`, `rejected` o `error` por cada una |
| `GET /leaderboard?track_id=&updated_after=` | Tabla con puntos; con `updated_after` solo trae filas si algo cambió |
| `GET /health` | `ok` |

Hay ejemplos listos para copiar en el [guion de la demo](docs/guion-demo.md).

## Carpetas

| Carpeta | Contenido |
|---|---|
| `backend/` | API en Rust: presentación, negocio y persistencia |
| `mobile/` | App Flutter para Android (e iOS sin probar) |
| `game/` | Código del juego en Three.js; `npm run build` lo deja en `mobile/assets/game` |
| `assets-src/` | Archivo de Blender y scripts que generan los `.glb` |
| `docs/` | Plan, guion de la demo, validación para tiendas e imágenes |

Para regenerar los modelos, desde la raíz:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --factory-startup --python assets-src/blender/build_all.py
```

El icono de Android e iOS se regenera igual, con `assets-src/blender/icon.py`.

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `copia .env.example a .env` | Falta `backend/.env`; créalo como en la instalación |
| `port is already allocated` | Cambia `API_PORT` en `backend/.env`, repite `docker compose up -d` y usa ese puerto en los Ajustes de la app. La base usa el 5433 |
| La API se reinicia con `password authentication failed` | Cambiaste la contraseña después de crear la base. Vuelve a la anterior o borra los datos con `docker compose down -v` |
| `Sin conexión con http://…` en un celular | Comprueba que ambos estén en la misma red y que el firewall permita el puerto 8090, o usa el cable con `adb reverse` |
| Funciona en el emulador y no en el celular | `10.0.2.2` solo existe en el emulador; cambia la URL en Ajustes |
| `Esta versión solo admite servidores https://` | Es un APK release; usa `flutter run` con el backend local |
| Una vuelta sigue pendiente después de sincronizar | El servidor o la base no respondieron. No se pierde: pulsa **Sincronizar** otra vez |
| Una vuelta aparece rechazada | El motivo sale debajo. No se reenvía |
| `adb` no se reconoce | Usa la ruta completa: `& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices` |
| `adb` dice `unauthorized` en el emulador | Otro programa, como ASUS GlideX, usa su propio adb. En la misma ventana ejecuta `$env:ANDROID_ADB_SERVER_PORT = 5038` y repite el comando |
| El juego va lento en el emulador | Activa la aceleración por hardware en su configuración, o usa un celular |
