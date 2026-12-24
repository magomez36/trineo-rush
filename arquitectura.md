# Arquitectura

Trineo Rush tiene tres piezas: el **juego** mide la vuelta, la **app** la guarda
y la envía, y el **backend** decide si vale y cuántos puntos da.

Se corre contra el reloj. La competencia ocurre en la tabla, y por eso el
servidor es el único que ordena y puntúa.

## Backend: tres capas

```mermaid
flowchart TB
    main["main.rs<br/>une las tres capas"]
    subgraph P["presentation · axum"]
        routes["routes.rs<br/>rutas y formato del lote"]
        dto["dto.rs · error.rs<br/>JSON y códigos HTTP"]
    end
    subgraph B["business · Rust sin infraestructura"]
        service["RaceService<br/>reglas"]
        port["trait RaceRepository<br/>puerto"]
    end
    subgraph D["persistence · sqlx"]
        pg["PgRaceRepository"]
    end
    memory["MemoryRepository<br/>solo en pruebas"]
    db[("PostgreSQL")]

    main --> P
    main --> D
    routes --> dto
    routes --> service
    service --> port
    pg -. implementa .-> port
    memory -. implementa .-> port
    pg --> db
```

Las flechas entre capas apuntan hacia `business`, que no conoce a las otras dos.
Lo comprueba una prueba (`src/architecture_test.rs`): si alguien usa axum o sqlx
en `business/`, `cargo test` falla. Por eso las reglas se prueban con un
repositorio en memoria, sin PostgreSQL.

### Por qué cada regla vive en su capa

| Regla | Dónde vive | Por qué ahí |
|---|---|---|
| `lap_ms > 40000` | `business/service.rs` | Es una decisión del juego. En una ruta, `/laps` y `/sync/batch` podrían aplicar límites distintos; en la base, cambiarla exigiría una migración |
| Puntos y empates | `business/service.rs` | Dependen de todos los pilotos, y eso solo lo ve el servidor. La app no copia la tabla de puntos para que no se contradigan |
| ¿Reintento o duplicado? | `business/service.rs` | Compara los datos: iguales es un reintento y devuelve el original; distintos es un conflicto |
| Un UUID se inserta una sola vez | `persistence` y clave primaria | Dos peticiones simultáneas solo las puede ordenar la base. Persistencia garantiza la atomicidad, pero no interpreta el resultado |
| Ninguna vuelta queda detrás del cursor | `persistence` | Usa un candado por circuito y la hora de la base; es un detalle de PostgreSQL |
| Devolver la tabla entera si algo cambió | `business/service.rs` | Un tiempo nuevo mueve los puestos de quienes no corrieron |
| 201, 200, 409, 422 y 503 | `presentation/error.rs` | HTTP es solo una forma de llegar al negocio |
| Un resultado por vuelta y máximo de 200 | `presentation/routes.rs` | Son decisiones del transporte: una vuelta mal formada no debe bloquear a las demás |

## App

```mermaid
flowchart TB
    subgraph juego["WebView · Three.js, incluido en la app"]
        controls["controls.js<br/>joystick y botones"]
        physics["physics.js<br/>física y cronómetro"]
        scene["scene.js<br/>dibujo 3D"]
        controls --> physics --> scene
    end
    server["GameServer<br/>127.0.0.1"]
    page["GamePage"]
    ui["Pantallas<br/>Carrera · Tabla · Vueltas"]
    app["AppController"]
    sync["SyncService"]
    store["RaceStore"]
    api["ApiClient"]
    sqlite[("SQLite")]
    backend["Backend"]

    server -- "archivos del juego" --> juego
    physics -- "tiempo de la vuelta" --> page
    page --> app
    ui <--> app
    app --> store
    app --> sync
    sync --> store
    sync --> api
    store <--> sqlite
    api <--> backend
```

- **Las pantallas solo leen SQLite.** La red escribe ahí y nunca llega directo a
  la interfaz; por eso todo se ve igual sin conexión.
- **El juego no guarda nada.** Avisa a Flutter, y solo muestra «Vuelta guardada»
  cuando la fila ya está en SQLite.
- **`physics.js` no conoce Three.js.** Avanza en pasos fijos de 1/120 s, así que
  da el mismo resultado en un celular lento y se prueba con Node.
- **No hay atajos.** Se suma cada metro recorrido con su signo, y un muro impide
  salir de la pista.
- **Servidor local:** el WebView bloquea la carga de módulos y modelos desde
  `file://`. `GameServer` los sirve dentro del propio teléfono, sin internet.
- **HTTPS:** el APK release rechaza un backend `http://`. La única excepción sin
  cifrar es `127.0.0.1`, para el juego.

| Regla | Dónde vive | Por qué ahí |
|---|---|---|
| Guardar primero y enviar después | `AppController` y `RaceStore` | La vuelta debe sobrevivir a un cierre o a un corte de red |
| El UUID se crea en el celular | `AppController` | Tiene que existir antes del primer envío para que todos los reintentos sean el mismo |
| `error` no cambia el estado | `RaceStore.applyResults` | Un fallo temporal no es un rechazo |
| No avisar del mínimo de 40000 ms | Ausente a propósito | La regla está solo en el servidor; la app muestra su respuesta |
| La tabla marca las filas provisionales | `domain/leaderboard.dart` | El jugador ve su tiempo sin conexión, pero sin puntos inventados |

## Sincronización

```mermaid
sequenceDiagram
    actor J as Jugador
    participant A as App
    participant L as SQLite
    participant S as Backend
    participant P as PostgreSQL

    Note over J,L: Sin conexión
    J->>A: Cruza la meta
    A->>L: INSERT con UUID, pending
    A-->>J: Vuelta guardada en el celular

    Note over J,P: Con conexión
    J->>A: Sincronizar
    A->>L: Lee las pending
    A->>S: POST /sync/batch
    loop Cada vuelta
        S->>S: Aplica las reglas
        alt Incumple una regla
            S->>S: rejected y su motivo
        else Es válida
            S->>P: INSERT ... ON CONFLICT DO NOTHING
            P-->>S: Nueva, o la que ya existía
        end
    end
    S-->>A: Un resultado por vuelta
    A->>L: synced, rejected o sigue pending
    loop Cada circuito
        A->>S: GET /leaderboard con updated_after
        S-->>A: Tabla completa si cambió, y server_time
        A->>L: Tabla y cursor en una transacción
    end
    A-->>J: Resumen
```

Si la respuesta se pierde, la app no sabe si el servidor guardó la vuelta. Sigue
`pending` y se reenvía con el mismo UUID; el servidor la reconoce y devuelve el
resultado original.

El cursor es siempre el `server_time` del servidor. El reloj del celular puede
estar mal, así que `recorded_at` es solo informativo.

## Estados de una vuelta

```mermaid
stateDiagram-v2
    [*] --> pending: cruza la meta
    pending --> pending: sin red, tiempo agotado o error del servidor
    pending --> synced: el servidor la acepta o ya la tenía
    pending --> rejected: incumple una regla
    synced --> [*]
    rejected --> [*]
```

`synced` y `rejected` son finales: no se reenvían ni se sobrescriben.

## Modelo de datos

El servidor guarda únicamente vueltas. La tabla de posiciones se calcula en cada
consulta, así que no puede quedar desactualizada.

```mermaid
erDiagram
    SERVIDOR_LAPS {
        uuid id PK "creado en el celular"
        text pilot_id
        text track_id
        bigint lap_ms
        timestamptz recorded_at "reloj del celular"
        timestamptz received_at "reloj del servidor"
    }
    APP_LAPS {
        integer seq PK "orden de registro"
        text id UK "el mismo UUID"
        text pilot_id
        text track_id
        integer lap_ms
        text recorded_at
        text sync_status "pending, synced o rejected"
        text reject_code
        text reject_message
    }
    APP_LEADERBOARD {
        text track_id PK
        text pilot_id PK
        integer lap_ms
        integer points "calculados por el servidor"
        integer position
    }
    APP_SYNC_CURSORS {
        text track_id PK
        text server_time "ultimo cursor recibido"
    }
    APP_LAPS |o--o| SERVIDOR_LAPS : "mismo id al sincronizar"
    SERVIDOR_LAPS }o--o{ APP_LEADERBOARD : "mejor vuelta por piloto"
    APP_SYNC_CURSORS ||--o{ APP_LEADERBOARD : "version descargada"
```

Las relaciones entre servidor y app son lógicas: son dos bases separadas. Los
pilotos y circuitos son un catálogo fijo de la app
(`mobile/lib/domain/catalog.dart`); el backend solo guarda sus identificadores.

## Límites conocidos

- No hay cuentas: dos celulares que usan el mismo piloto comparten puesto.
- El servidor confía en el tiempo que envía la app. El mínimo de 40000 ms frena
  lo imposible, no a quien falsifique una petición.
- La sincronización es manual, con el botón.
