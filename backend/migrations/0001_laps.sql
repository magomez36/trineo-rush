-- La clave primaria es la última barrera de idempotencia: aunque dos peticiones
-- con el mismo UUID lleguen a la vez, solo una inserta.
-- El mínimo de 40000 ms NO se repite aquí: es una regla de negocio y vive en
-- business/. Duplicarla obligaría a migrar la base para cambiarla.
CREATE TABLE laps (
    id          UUID        PRIMARY KEY,
    pilot_id    TEXT        NOT NULL,
    track_id    TEXT        NOT NULL,
    lap_ms      BIGINT      NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL, -- reloj del celular, solo informativo
    received_at TIMESTAMPTZ NOT NULL  -- reloj del servidor, manda en la sincronización
);

-- Cubre "mejor vuelta de cada piloto en un circuito".
CREATE INDEX laps_best_idx ON laps (track_id, pilot_id, lap_ms, received_at, id);
