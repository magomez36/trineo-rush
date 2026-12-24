use std::sync::Arc;

use axum::extract::rejection::{JsonRejection, QueryRejection};
use axum::extract::{Query, State};
use axum::http::StatusCode;
use axum::routing::{get, post};
use axum::{Json, Router};

use super::dto::*;
use super::error::ApiError;
use crate::business::{RaceRepository, RaceService, ServiceError};

/// Límite de transporte, no de negocio: acota el trabajo de una petición.
pub const MAX_BATCH: usize = 200;

type Service<R> = State<Arc<RaceService<R>>>;

/// Genérico sobre el repositorio para probar HTTP sin PostgreSQL.
pub fn router<R: RaceRepository>(service: Arc<RaceService<R>>) -> Router {
    Router::new()
        .route("/health", get(|| async { "ok" }))
        .route("/laps", post(post_lap::<R>))
        .route("/sync/batch", post(post_batch::<R>))
        .route("/leaderboard", get(get_leaderboard::<R>))
        .with_state(service)
}

/// 201 si la vuelta es nueva, 200 si es un reintento.
async fn post_lap<R: RaceRepository>(
    State(service): Service<R>,
    body: Result<Json<LapRequest>, JsonRejection>,
) -> Result<(StatusCode, Json<LapResponse>), ApiError> {
    let Json(request) = body?;
    let registered = service.register_lap(request.into()).await?;
    let status = if registered.created { StatusCode::CREATED } else { StatusCode::OK };
    Ok((status, Json(registered.into())))
}

/// Responde 200 aunque haya rechazos: el resultado va vuelta por vuelta.
async fn post_batch<R: RaceRepository>(
    State(service): Service<R>,
    body: Result<Json<BatchRequest>, JsonRejection>,
) -> Result<Json<BatchResponse>, ApiError> {
    let Json(request) = body?;
    if request.laps.len() > MAX_BATCH {
        return Err(ApiError {
            status: StatusCode::PAYLOAD_TOO_LARGE,
            code: "batch_too_large",
            message: format!("máximo {MAX_BATCH} vueltas por lote"),
        });
    }

    let mut results: Vec<BatchResult> = Vec::with_capacity(request.laps.len());
    let mut unavailable = false;
    for raw in request.laps {
        // Con la base caída, cada intento agotaría su espera. Tras el primer
        // fallo, el resto se devuelve como 'error' y la app lo reintentará.
        let result = if unavailable {
            BatchResult {
                id: lap_id(&raw),
                status: BatchStatus::Error,
                code: Some("unavailable"),
                message: None,
            }
        } else {
            sync_one(&service, raw).await
        };
        unavailable = result.status == BatchStatus::Error;
        results.push(result);
    }
    Ok(Json(BatchResponse { results }))
}

fn lap_id(raw: &serde_json::Value) -> Option<String> {
    raw.get("id").and_then(|id| id.as_str()).map(str::to_owned)
}

async fn sync_one<R: RaceRepository>(
    service: &RaceService<R>,
    raw: serde_json::Value,
) -> BatchResult {
    let id = lap_id(&raw);
    let request: LapRequest = match serde_json::from_value(raw) {
        Ok(request) => request,
        Err(error) => {
            return BatchResult {
                id,
                status: BatchStatus::Rejected,
                code: Some("malformed"),
                message: Some(error.to_string()),
            };
        }
    };
    match service.register_lap(request.into()).await {
        Ok(_) => BatchResult { id, status: BatchStatus::Synced, code: None, message: None },
        Err(error) => {
            let status = match error {
                ServiceError::Rejected(_) => BatchStatus::Rejected,
                ServiceError::Unavailable(_) => BatchStatus::Error,
            };
            let error = ApiError::from(error);
            BatchResult { id, status, code: Some(error.code), message: Some(error.message) }
        }
    }
}

async fn get_leaderboard<R: RaceRepository>(
    State(service): Service<R>,
    query: Result<Query<LeaderboardQuery>, QueryRejection>,
) -> Result<Json<LeaderboardResponse>, ApiError> {
    let Query(query) = query?;
    let board = service.leaderboard(&query.track_id, query.updated_after).await?;
    Ok(Json(board.into()))
}
