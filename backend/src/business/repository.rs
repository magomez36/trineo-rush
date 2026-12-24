use std::future::Future;

use chrono::{DateTime, Utc};
use thiserror::Error;

use super::model::{Lap, StoredLap};

/// Fallo de infraestructura. El detalle se conserva para los logs, pero sin
/// exponer tipos de la base de datos al negocio.
#[derive(Debug, Error)]
#[error("fallo del almacenamiento: {0}")]
pub struct RepositoryError(pub String);

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum InsertOutcome {
    Inserted(StoredLap),
    /// Ya había una vuelta con ese UUID. Se devuelve la guardada y el negocio
    /// decide si es un reintento legítimo o un duplicado.
    AlreadyExists(StoredLap),
}

/// Mejor vuelta de cada piloto, sin orden garantizado.
#[derive(Debug, Clone)]
pub struct TrackBests {
    pub server_time: DateTime<Utc>,
    pub bests: Vec<StoredLap>,
}

/// Puerto que el negocio necesita. Se define aquí, y no en `persistence/`, para
/// que la dependencia apunte hacia el negocio y no al revés.
pub trait RaceRepository: Send + Sync + 'static {
    /// Inserta de forma atómica, o devuelve la vuelta que ya usa ese UUID.
    fn insert_if_absent(
        &self,
        lap: &Lap,
    ) -> impl Future<Output = Result<InsertOutcome, RepositoryError>> + Send;

    /// Contrato: toda vuelta que no aparezca aquí recibirá después un
    /// `received_at` igual o posterior a `server_time`. Sin esa garantía, un
    /// cliente podría saltarse vueltas al usar `server_time` como cursor.
    /// Si un piloto repite su mejor tiempo, cuenta la vuelta recibida antes.
    fn track_bests(
        &self,
        track_id: &str,
    ) -> impl Future<Output = Result<TrackBests, RepositoryError>> + Send;
}
