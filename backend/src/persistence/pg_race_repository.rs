use chrono::{DateTime, Utc};
use sqlx::{FromRow, PgConnection, PgPool};
use uuid::Uuid;

use crate::business::{InsertOutcome, Lap, RaceRepository, RepositoryError, StoredLap, TrackBests};

pub struct PgRaceRepository {
    pool: PgPool,
}

impl PgRaceRepository {
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }
}

/// Fila de la tabla. Es un tipo aparte para que el modelo de negocio no lleve
/// derives de sqlx.
#[derive(FromRow)]
struct LapRow {
    id: Uuid,
    pilot_id: String,
    track_id: String,
    lap_ms: i64,
    recorded_at: DateTime<Utc>,
    received_at: DateTime<Utc>,
}

impl From<LapRow> for StoredLap {
    fn from(row: LapRow) -> Self {
        StoredLap {
            lap: Lap {
                id: row.id,
                pilot_id: row.pilot_id,
                track_id: row.track_id,
                lap_ms: row.lap_ms,
                recorded_at: row.recorded_at,
            },
            received_at: row.received_at,
        }
    }
}

impl From<sqlx::Error> for RepositoryError {
    fn from(error: sqlx::Error) -> Self {
        RepositoryError(error.to_string())
    }
}

/// Hora del servidor. `clock_timestamp()` y no `now()`: `now()` es la hora de
/// inicio de la transacción, anterior a la espera por el candado.
async fn server_time(conn: &mut PgConnection) -> Result<DateTime<Utc>, sqlx::Error> {
    sqlx::query_scalar("SELECT clock_timestamp()").fetch_one(conn).await
}

impl RaceRepository for PgRaceRepository {
    async fn insert_if_absent(&self, lap: &Lap) -> Result<InsertOutcome, RepositoryError> {
        let mut tx = self.pool.begin().await?;

        // Candado por circuito hasta el commit. Sin él, una vuelta podría tomar
        // su hora, tardar en confirmarse y quedar detrás del cursor de un
        // cliente que consultó mientras tanto: nunca la descargaría.
        sqlx::query("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))")
            .bind(&lap.track_id)
            .execute(&mut *tx)
            .await?;
        let received_at = server_time(&mut tx).await?;

        let inserted: Option<LapRow> = sqlx::query_as(
            "INSERT INTO laps (id, pilot_id, track_id, lap_ms, recorded_at, received_at)
             VALUES ($1, $2, $3, $4, $5, $6)
             ON CONFLICT (id) DO NOTHING
             RETURNING id, pilot_id, track_id, lap_ms, recorded_at, received_at",
        )
        .bind(lap.id)
        .bind(&lap.pilot_id)
        .bind(&lap.track_id)
        .bind(lap.lap_ms)
        .bind(lap.recorded_at)
        .bind(received_at)
        .fetch_optional(&mut *tx)
        .await?;

        let outcome = match inserted {
            Some(row) => InsertOutcome::Inserted(row.into()),
            None => {
                let existing: LapRow = sqlx::query_as(
                    "SELECT id, pilot_id, track_id, lap_ms, recorded_at, received_at
                     FROM laps WHERE id = $1",
                )
                .bind(lap.id)
                .fetch_one(&mut *tx)
                .await?;
                InsertOutcome::AlreadyExists(existing.into())
            }
        };
        tx.commit().await?;
        Ok(outcome)
    }

    async fn track_bests(&self, track_id: &str) -> Result<TrackBests, RepositoryError> {
        let mut tx = self.pool.begin().await?;

        // Compartido: las lecturas no se bloquean entre sí, pero esperan a las
        // inserciones en curso antes de tomar la hora.
        sqlx::query("SELECT pg_advisory_xact_lock_shared(hashtextextended($1, 0))")
            .bind(track_id)
            .execute(&mut *tx)
            .await?;
        let server_time = server_time(&mut tx).await?;

        let rows: Vec<LapRow> = sqlx::query_as(
            "SELECT DISTINCT ON (pilot_id)
                    id, pilot_id, track_id, lap_ms, recorded_at, received_at
             FROM laps WHERE track_id = $1
             ORDER BY pilot_id, lap_ms, received_at, id",
        )
        .bind(track_id)
        .fetch_all(&mut *tx)
        .await?;
        tx.commit().await?;

        Ok(TrackBests { server_time, bests: rows.into_iter().map(Into::into).collect() })
    }
}

/// Requieren PostgreSQL, por eso se ignoran por defecto:
/// `TEST_DATABASE_URL=... cargo test -- --ignored`
#[cfg(test)]
mod tests {
    use super::*;
    use crate::business::RaceService;

    async fn service() -> std::sync::Arc<RaceService<PgRaceRepository>> {
        let url = std::env::var("TEST_DATABASE_URL").expect("falta TEST_DATABASE_URL");
        let pool = PgPool::connect(&url).await.unwrap();
        sqlx::migrate!().run(&pool).await.unwrap();
        std::sync::Arc::new(RaceService::new(PgRaceRepository::new(pool)))
    }

    fn lap(track: &str, pilot: &str, lap_ms: i64) -> Lap {
        Lap {
            id: Uuid::new_v4(),
            pilot_id: pilot.into(),
            track_id: track.into(),
            lap_ms,
            recorded_at: Utc::now(),
        }
    }

    #[tokio::test]
    #[ignore = "requiere PostgreSQL"]
    async fn el_mismo_uuid_en_paralelo_se_inserta_una_sola_vez() {
        let service = service().await;
        let track = format!("test-{}", Uuid::new_v4());
        let lap = lap(&track, "nilo", 50_000);
        let tasks: Vec<_> = (0..20)
            .map(|_| {
                let (service, lap) = (service.clone(), lap.clone());
                tokio::spawn(async move { service.register_lap(lap).await.unwrap().created })
            })
            .collect();
        let mut created = 0;
        for task in tasks {
            created += usize::from(task.await.unwrap());
        }
        assert_eq!(created, 1);
    }

    #[tokio::test]
    #[ignore = "requiere PostgreSQL"]
    async fn mejor_tiempo_y_cursor_con_sql_real() {
        let service = service().await;
        let track = format!("test-{}", Uuid::new_v4());
        for (pilot, ms) in [("nilo", 60_000), ("nilo", 50_000), ("bruma", 55_000)] {
            service.register_lap(lap(&track, pilot, ms)).await.unwrap();
        }
        let table = service.leaderboard(&track, None).await.unwrap();
        let rows: Vec<_> = table
            .standings
            .iter()
            .map(|s| (s.best.lap.pilot_id.as_str(), s.best.lap.lap_ms, s.points))
            .collect();
        assert_eq!(rows, [("nilo", 50_000, 25), ("bruma", 55_000, 18)]);

        let cursor = Some(table.server_time);
        assert!(!service.leaderboard(&track, cursor).await.unwrap().changed);
        service.register_lap(lap(&track, "bruma", 45_000)).await.unwrap();
        assert!(service.leaderboard(&track, cursor).await.unwrap().changed);
    }
}
