//! Repositorio en memoria para las pruebas. Cumple el mismo contrato que el de
//! PostgreSQL, con un reloj que avanza un segundo por inserción.

use std::collections::HashMap;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};

use chrono::{DateTime, TimeDelta, Utc};

use super::{InsertOutcome, Lap, RaceRepository, RepositoryError, StoredLap, TrackBests};

#[derive(Default)]
pub struct MemoryRepository {
    laps: Mutex<Vec<StoredLap>>,
    /// Simula una base caída.
    pub offline: AtomicBool,
}

impl MemoryRepository {
    fn check_online(&self) -> Result<(), RepositoryError> {
        if self.offline.load(Ordering::Relaxed) {
            return Err(RepositoryError("sin conexión".into()));
        }
        Ok(())
    }

    fn time_at(inserted: usize) -> DateTime<Utc> {
        DateTime::UNIX_EPOCH + TimeDelta::seconds(inserted as i64)
    }
}

impl RaceRepository for MemoryRepository {
    async fn insert_if_absent(&self, lap: &Lap) -> Result<InsertOutcome, RepositoryError> {
        self.check_online()?;
        let mut laps = self.laps.lock().unwrap();
        if let Some(existing) = laps.iter().find(|stored| stored.lap.id == lap.id) {
            return Ok(InsertOutcome::AlreadyExists(existing.clone()));
        }
        let stored = StoredLap { lap: lap.clone(), received_at: Self::time_at(laps.len()) };
        laps.push(stored.clone());
        Ok(InsertOutcome::Inserted(stored))
    }

    async fn track_bests(&self, track_id: &str) -> Result<TrackBests, RepositoryError> {
        self.check_online()?;
        let laps = self.laps.lock().unwrap();
        let mut bests: HashMap<&str, &StoredLap> = HashMap::new();
        for stored in laps.iter().filter(|stored| stored.lap.track_id == track_id) {
            let best = bests.entry(&stored.lap.pilot_id).or_insert(stored);
            if stored.lap.lap_ms < best.lap.lap_ms {
                *best = stored;
            }
        }
        Ok(TrackBests {
            server_time: Self::time_at(laps.len()),
            bests: bests.into_values().cloned().collect(),
        })
    }
}
