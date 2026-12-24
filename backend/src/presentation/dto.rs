use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use crate::business::{Lap, Leaderboard, Registered, RuleViolation, Standing};

#[derive(Deserialize)]
pub struct LapRequest {
    pub id: Uuid,
    pub pilot_id: String,
    pub track_id: String,
    pub lap_ms: i64,
    pub recorded_at: DateTime<Utc>,
}

impl From<LapRequest> for Lap {
    fn from(dto: LapRequest) -> Self {
        Lap {
            id: dto.id,
            pilot_id: dto.pilot_id,
            track_id: dto.track_id,
            lap_ms: dto.lap_ms,
            recorded_at: dto.recorded_at,
        }
    }
}

#[derive(Serialize)]
pub struct LapResponse {
    id: Uuid,
    pilot_id: String,
    track_id: String,
    lap_ms: i64,
    recorded_at: DateTime<Utc>,
    received_at: DateTime<Utc>,
}

impl From<Registered> for LapResponse {
    fn from(Registered { stored, .. }: Registered) -> Self {
        LapResponse {
            id: stored.lap.id,
            pilot_id: stored.lap.pilot_id,
            track_id: stored.lap.track_id,
            lap_ms: stored.lap.lap_ms,
            recorded_at: stored.lap.recorded_at,
            received_at: stored.received_at,
        }
    }
}

/// Cada vuelta llega como JSON sin interpretar: si una está mal formada se
/// rechaza ella sola, en vez de bloquear para siempre el lote completo.
#[derive(Deserialize)]
pub struct BatchRequest {
    pub laps: Vec<serde_json::Value>,
}

#[derive(Serialize)]
pub struct BatchResponse {
    pub results: Vec<BatchResult>,
}

#[derive(Serialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum BatchStatus {
    Synced,
    Rejected,
    /// Fallo transitorio: la app debe dejar la vuelta en `pending`.
    Error,
}

/// En el mismo orden que la petición.
#[derive(Serialize)]
pub struct BatchResult {
    pub id: Option<String>,
    pub status: BatchStatus,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub code: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub message: Option<String>,
}

#[derive(Deserialize)]
pub struct LeaderboardQuery {
    pub track_id: String,
    pub updated_after: Option<DateTime<Utc>>,
}

#[derive(Serialize)]
pub struct LeaderboardResponse {
    track_id: String,
    server_time: DateTime<Utc>,
    changed: bool,
    entries: Vec<LeaderboardEntry>,
}

#[derive(Serialize)]
struct LeaderboardEntry {
    position: usize,
    pilot_id: String,
    lap_id: Uuid,
    lap_ms: i64,
    points: u32,
    updated_at: DateTime<Utc>,
}

impl From<Leaderboard> for LeaderboardResponse {
    fn from(board: Leaderboard) -> Self {
        LeaderboardResponse {
            track_id: board.track_id,
            server_time: board.server_time,
            changed: board.changed,
            entries: board.standings.into_iter().map(Into::into).collect(),
        }
    }
}

impl From<Standing> for LeaderboardEntry {
    fn from(standing: Standing) -> Self {
        LeaderboardEntry {
            position: standing.position,
            pilot_id: standing.best.lap.pilot_id,
            lap_id: standing.best.lap.id,
            lap_ms: standing.best.lap.lap_ms,
            points: standing.points,
            updated_at: standing.best.received_at,
        }
    }
}

/// Código estable para que la app no dependa del texto del mensaje.
pub fn violation_code(violation: &RuleViolation) -> &'static str {
    match violation {
        RuleViolation::LapTooFast { .. } => "lap_too_fast",
        RuleViolation::DuplicateId(_) => "duplicate_id",
        RuleViolation::InvalidIdentifier(_) => "invalid_identifier",
    }
}
