use chrono::{DateTime, Utc};
use thiserror::Error;
use uuid::Uuid;

/// Vuelta tal como la registró el celular.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Lap {
    pub id: Uuid,
    pub pilot_id: String,
    pub track_id: String,
    pub lap_ms: i64,
    pub recorded_at: DateTime<Utc>,
}

/// Vuelta aceptada, con la hora del servidor.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StoredLap {
    pub lap: Lap,
    pub received_at: DateTime<Utc>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Standing {
    pub position: usize,
    pub points: u32,
    pub best: StoredLap,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Leaderboard {
    pub track_id: String,
    /// El cliente lo devuelve como `updated_after` en su próxima consulta.
    pub server_time: DateTime<Utc>,
    /// `false`: nada cambió desde `updated_after` y `standings` va vacío.
    pub changed: bool,
    pub standings: Vec<Standing>,
}

/// Rechazos definitivos: reenviar la misma vuelta nunca cambiará el resultado.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum RuleViolation {
    #[error("lap_ms debe ser mayor que {min_exclusive}; se recibió {lap_ms}")]
    LapTooFast { lap_ms: i64, min_exclusive: i64 },
    #[error("el UUID {0} ya pertenece a otra vuelta")]
    DuplicateId(Uuid),
    #[error("{0} debe tener entre 1 y 64 caracteres: a-z, 0-9, '-' o '_'")]
    InvalidIdentifier(&'static str),
}
