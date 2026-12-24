# Guion de la demo

Dura unos 12 minutos. Muestra que la app funciona sin conexión, que repetir un
envío no duplica nada y que el servidor rechaza un tiempo imposible.

Trineo Rush es **contra el reloj**: en la pista se corre solo y se compite en la
tabla de cada circuito.

Los comandos son para PowerShell, desde la raíz del repositorio. Usa la misma
ventana durante toda la demo.

## Antes de la clase

Haz esto con internet: Docker y Flutter descargan dependencias la primera vez.
Después, la demo completa funciona **sin internet**. Si hay que volver a levantar
el backend sin conexión, quita `--build`, que consulta Docker Hub.

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$api = "http://localhost:8090"

docker compose -f backend/docker-compose.yml up -d --build --wait
Invoke-RestMethod "$api/health"
```

Resultado: `ok`.

Abre el emulador (`flutter emulators --launch ID`) e instala la app en modo
debug, que incluye el botón de la vuelta inválida:

```powershell
cd mobile
flutter build apk --debug
& $adb install -r build/app/outputs/flutter-apk/app-debug.apk
cd ..
```

Resultado: `Success`.

Para empezar con todo vacío. **Borra las vueltas** de la app y del servidor:

```powershell
& $adb shell pm clear com.trineorush.app
docker exec trineo-rush-db-1 psql -U trineo -c "TRUNCATE laps"
& $adb shell am start -n com.trineorush.app/com.trineorush.trineo_rush.MainActivity
```

Resultado: `Success`, `TRUNCATE TABLE` y la app abierta con **Sincronizar (0)**.

## 1. Las reglas se prueban sin base de datos (1 min)

> «Las reglas están en `business`, que no conoce ni HTTP ni PostgreSQL.»

```powershell
cd backend
cargo test
cd ..
```

Resultado: `18 passed; 0 failed; 2 ignored`. Las dos omitidas son las que
necesitan PostgreSQL. Señala `business_no_depende_de_las_otras_capas`.

## 2. Dos vueltas en modo avión (3 min)

```powershell
& $adb shell cmd connectivity airplane-mode enable
```

En la app:

1. Elige **Nilo** y **Lago Helado**, el circuito más corto.
2. **Iniciar / Registrar vuelta** → **Empezar**. Mantén **Acelerar** y gira con
   el joystick. La vuelta dura cerca de un minuto.
3. En la meta aparece **Vuelta guardada en el celular**. Pulsa **Salir**.
4. Repite con **Bruma**.

Resultado: **Sincronizar (2)**. En **Vueltas** hay dos pendientes; en **Tabla**,
con Lago Helado elegido, los tiempos salen como provisionales y sin puntos.

> «Los puntos no aparecen porque solo los decide el servidor.»

Cierra la app a la fuerza y ábrela de nuevo:

```powershell
& $adb shell am force-stop com.trineorush.app
& $adb shell am start -n com.trineorush.app/com.trineorush.trineo_rush.MainActivity
```

Resultado: sigue diciendo **Sincronizar (2)**. Las vueltas están en SQLite.

El servidor todavía no sabe nada:

```powershell
docker exec trineo-rush-db-1 psql -U trineo -c "SELECT count(*) FROM laps"
```

Resultado: `0`.

## 3. Reconectar y sincronizar dos veces (2 min)

```powershell
& $adb shell cmd connectivity airplane-mode disable
```

Espera a que vuelva el icono de red. La app se reabrió en Aldea Nevada: elige otra
vez **Lago Helado** y pulsa **Sincronizar**.

Resultado: **Sincronizar (0)** y las dos vueltas **Sincronizadas**. En **Tabla**,
el más rápido tiene 25 puntos y el otro 18.

Pulsa **Sincronizar** otra vez y cuenta las filas:

```powershell
docker exec trineo-rush-db-1 psql -U trineo -c "SELECT pilot_id, track_id, lap_ms FROM laps ORDER BY lap_ms"
```

Resultado: siguen siendo dos.

## 4. Idempotencia, a la vista (2 min)

> «¿Y si la respuesta se pierde y la app reenvía? Mandemos la misma vuelta dos
> veces, con el mismo UUID.»

```powershell
function Enviar($vuelta) {
  try {
    $r = Invoke-WebRequest "$api/laps" -Method Post -ContentType "application/json" -Body ($vuelta | ConvertTo-Json) -UseBasicParsing
    "$($r.StatusCode) $($r.Content)"
  } catch {
    $cuerpo = $_.ErrorDetails.Message
    if (-not $cuerpo) {
      $lector = New-Object IO.StreamReader($_.Exception.Response.GetResponseStream())
      $cuerpo = $lector.ReadToEnd()
    }
    "$([int]$_.Exception.Response.StatusCode) $cuerpo"
  }
}

$vuelta = @{
  id = [guid]::NewGuid().ToString()
  pilot_id = "copo"; track_id = "lago-helado"; lap_ms = 65000
  recorded_at = "2026-12-24T20:00:00Z"
}
Enviar $vuelta
Enviar $vuelta
```

Resultado: primero `201` (nueva) y luego `200` (reintento), con el mismo
`received_at`.

El mismo UUID con otro tiempo no es un reintento:

```powershell
$vuelta.lap_ms = 50000
Enviar $vuelta
```

Resultado: `409` y `duplicate_id`.

## 5. Un tiempo imposible (1 min)

En la app, pulsa **Prueba: vuelta de 39000 ms** y luego **Sincronizar**.

Resultado: en **Vueltas** aparece **Rechazada** con el motivo. No vuelve a
enviarse. En la API ocurre lo mismo, y el límite es estricto:

```powershell
$vuelta.id = [guid]::NewGuid().ToString()
$vuelta.lap_ms = 40000
Enviar $vuelta
```

Resultado: `422` y `lap_too_fast`.

## 6. Un fallo no es un rechazo (2 min, opcional)

```powershell
docker compose -f backend/docker-compose.yml stop db
$vuelta.id = [guid]::NewGuid().ToString()
$vuelta.lap_ms = 66000
Enviar $vuelta
```

Resultado: `503` y `unavailable`. La vuelta es válida, pero nadie pudo guardarla.
Es la diferencia con el `422`: esto sí se reintenta.

```powershell
docker compose -f backend/docker-compose.yml start db
Start-Sleep 8
Enviar $vuelta
```

Resultado: `201`. El mismo envío ahora funciona.

Con más tiempo, hazlo en la app: detén la base, corre una vuelta y pulsa
**Sincronizar**. Queda **pendiente**; al volver la base, se sincroniza.

> Curiosidad: la vuelta de 39000 ms se rechaza incluso con la base detenida. El
> negocio la descarta antes de llegar a la persistencia.

## Al terminar

```powershell
docker compose -f backend/docker-compose.yml stop
```

Conserva los datos. Cierra el emulador desde su ventana.

## Plan B

| Si falla… | Haz esto |
|---|---|
| **Internet del aula** | Nada cambia: el emulador, la API y la base están en tu computadora |
| **El wifi entre el celular y la computadora** | Conecta el USB, ejecuta `& $adb reverse tcp:8090 tcp:8090` y pon `http://127.0.0.1:8090` en Ajustes. El modo avión no corta el cable: para mostrar una caída, usa el paso 6 |
| **El celular** | Usa el emulador, que ya tienes abierto |
| **El emulador** | Muestra el juego en el navegador (abajo) y sigue con los pasos 4 y 5 por la API |
| **Docker** | Haz el paso 1: `cargo test` cubre idempotencia, mínimo, puntos y base caída sin contenedores. La app sigue guardando vueltas |
| **Todo** | Usa las capturas del [README](../README.md) y los diagramas de [arquitectura](../arquitectura.md) |

El juego en el navegador se maneja con las flechas. Ahí no se guardan vueltas:

```powershell
cd game
npm ci          # solo la primera vez, con internet
npm run serve   # abre http://127.0.0.1:8123/index.html?track=lago-helado
```

## Preguntas probables

- **¿Por qué el mínimo no está en la app?** Porque habría dos copias de la regla
  y podrían contradecirse. Decide el servidor.
- **¿Por qué un tiempo nuevo descarga la tabla completa?** Porque puede mover los
  puestos y puntos de los demás.
- **¿Se puede hacer trampa?** Sí, enviando una petición falsa con un tiempo
  creíble: no hay cuentas ni firma. Está en los límites de `arquitectura.md`.
- **¿Y los rivales?** Se corre contra el reloj; los rivales están en la tabla.
