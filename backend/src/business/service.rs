use chrono::{DateTime, SubsecRound, Utc};
use thiserror::Error;

use super::model::{Lap, Leaderboard, RuleViolation, Standing, StoredLap};
use super::repository::{InsertOutcome, RaceRepository, RepositoryError};

/// Límite estricto: una vuelta de exactamente 40000 ms se rechaza.
const MIN_LAP_MS_EXCLUSIVE: i64 = 40_000;

/// Puntos del puesto 1 al 10. Del 11 en adelante, 0.
const POINTS: [u32; 10] = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1];

#[derive(Debug, Error)]
pub enum ServiceError {
    /// Definitivo: el cliente no debe reintentar.
    #[error(transparent)]
    Rejected(#[from] RuleViolation),
    /// Transitorio: el cliente debe conservar la vuelta y reintentar.
    #[error(transparent)]
    Unavailable(#[from] RepositoryError),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Registered {
    pub stored: StoredLap,
    /// `false` cuando es un reintento de una vuelta ya aceptada.
    pub created: bool,
}

pub struct RaceService<R> {
    repository: R,
}

impl<R: RaceRepository> RaceService<R> {
    pub fn new(repository: R) -> Self {
        Self { repository }
    }

    /// Registra una vuelta de forma idempotente.
    ///
    /// Si la respuesta se pierde por la red, la app reenvía el mismo UUID; eso
    /// debe ser un éxito. Solo es un duplicado si trae datos distintos.
    pub async fn register_lap(&self, mut lap: Lap) -> Result<Registered, ServiceError> {
        // Dart, Rust y PostgreSQL usan precisiones distintas. Sin normalizar,
        // un reintento idéntico podría parecer una vuelta diferente.
        lap.recorded_at = lap.recorded_at.trunc_subsecs(3);
        validate(&lap)?;

        match self.repository.insert_if_absent(&lap).await? {
            InsertOutcome::Inserted(stored) => Ok(Registered { stored, created: true }),
            InsertOutcome::AlreadyExists(stored) if stored.lap == lap => {
                Ok(Registered { stored, created: false })
            }
            InsertOutcome::AlreadyExists(_) => Err(RuleViolation::DuplicateId(lap.id).into()),
        }
    }

    /// Tabla de un circuito. Con `updated_after`, solo trae filas si algo cambió.
    ///
    /// Cuando cambia un mejor tiempo se devuelve la tabla entera: también se
    /// mueven los puestos y puntos de pilotos que no corrieron.
    pub async fn leaderboard(
        &self,
        track_id: &str,
        updated_after: Option<DateTime<Utc>>,
    ) -> Result<Leaderboard, ServiceError> {
        validate_identifier("track_id", track_id)?;
        let snapshot = self.repository.track_bests(track_id).await?;

        // `>=` a propósito: repetir una tabla es inofensivo; perder un cambio
        // que cayó justo en el instante del cursor, no.
        let changed = updated_after
            .is_none_or(|after| snapshot.bests.iter().any(|best| best.received_at >= after));

        Ok(Leaderboard {
            track_id: track_id.to_owned(),
            server_time: snapshot.server_time,
            changed,
            standings: if changed { rank(snapshot.bests) } else { Vec::new() },
        })
    }
}

fn validate(lap: &Lap) -> Result<(), RuleViolation> {
    validate_identifier("pilot_id", &lap.pilot_id)?;
    validate_identifier("track_id", &lap.track_id)?;
    if lap.lap_ms <= MIN_LAP_MS_EXCLUSIVE {
        return Err(RuleViolation::LapTooFast {
            lap_ms: lap.lap_ms,
            min_exclusive: MIN_LAP_MS_EXCLUSIVE,
        });
    }
    Ok(())
}

fn validate_identifier(field: &'static str, value: &str) -> Result<(), RuleViolation> {
    let valid = (1..=64).contains(&value.len())
        && value
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-' || b == b'_');
    if valid { Ok(()) } else { Err(RuleViolation::InvalidIdentifier(field)) }
}

/// Ordena y puntúa. En un empate gana quien llegó antes al servidor; el UUID
/// solo evita que el orden varíe entre consultas.
fn rank(mut bests: Vec<StoredLap>) -> Vec<Standing> {
    bests.sort_by_key(|best| (best.lap.lap_ms, best.received_at, best.lap.id));
    bests
        .into_iter()
        .enumerate()
        .map(|(index, best)| Standing {
            position: index + 1,
            points: POINTS.get(index).copied().unwrap_or(0),
            best,
        })
        .collect()
}
