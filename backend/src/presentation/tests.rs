//! Contrato HTTP, con el repositorio en memoria.

use std::sync::Arc;
use std::sync::atomic::Ordering;

use axum::Router;
use axum::body::{Body, to_bytes};
use axum::http::{Request, StatusCode};
use serde_json::{Value, json};
use tower::ServiceExt;
use uuid::Uuid;

use super::router;
use crate::business::RaceService;
use crate::business::memory::MemoryRepository;

fn app() -> Router {
    router(Arc::new(RaceService::new(MemoryRepository::default())))
}

fn lap(lap_ms: i64) -> Value {
    json!({
        "id": Uuid::new_v4(), "pilot_id": "nilo", "track_id": "aldea-nevada",
        "lap_ms": lap_ms, "recorded_at": "2026-12-24T20:00:00.123456Z"
    })
}

async fn send(app: &Router, request: Request<Body>) -> (StatusCode, Value) {
    let response = app.clone().oneshot(request).await.unwrap();
    let status = response.status();
    let bytes = to_bytes(response.into_body(), usize::MAX).await.unwrap();
    (status, serde_json::from_slice(&bytes).unwrap())
}

async fn post(app: &Router, uri: &str, body: &Value) -> (StatusCode, Value) {
    let request = Request::post(uri)
        .header("content-type", "application/json")
        .body(Body::from(body.to_string()))
        .unwrap();
    send(app, request).await
}

async fn get(app: &Router, uri: &str) -> (StatusCode, Value) {
    send(app, Request::get(uri).body(Body::empty()).unwrap()).await
}

#[tokio::test]
async fn post_laps_es_idempotente() {
    let app = app();
    let mut body = lap(50_000);
    let (first, original) = post(&app, "/laps", &body).await;
    let (second, repeated) = post(&app, "/laps", &body).await;
    assert_eq!((first, second), (StatusCode::CREATED, StatusCode::OK));
    assert_eq!(original, repeated);

    body["lap_ms"] = json!(60_000);
    let (status, error) = post(&app, "/laps", &body).await;
    assert_eq!((status, &error["code"]), (StatusCode::CONFLICT, &json!("duplicate_id")));
}

#[tokio::test]
async fn post_laps_rechaza_un_tiempo_invalido() {
    let (status, error) = post(&app(), "/laps", &lap(40_000)).await;
    assert_eq!(status, StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(error["code"], "lap_too_fast");
}

#[tokio::test]
async fn el_lote_responde_vuelta_por_vuelta() {
    let app = app();
    let good = lap(50_000);
    let body = json!({ "laps": [good, lap(39_000), { "id": "no-es-uuid" }, good] });
    let (status, response) = post(&app, "/sync/batch", &body).await;
    assert_eq!(status, StatusCode::OK);

    let results = response["results"].as_array().unwrap();
    let statuses: Vec<_> = results.iter().map(|r| r["status"].as_str().unwrap()).collect();
    assert_eq!(statuses, ["synced", "rejected", "rejected", "synced"]);
    assert_eq!(results[0]["id"], good["id"]);
    assert_eq!(results[1]["code"], "lap_too_fast");
    assert_eq!(results[2]["id"], "no-es-uuid");
}

#[tokio::test]
async fn una_base_caida_no_se_confunde_con_un_rechazo() {
    let repository = MemoryRepository::default();
    repository.offline.store(true, Ordering::Relaxed);
    let app = router(Arc::new(RaceService::new(repository)));

    let (_, response) =
        post(&app, "/sync/batch", &json!({ "laps": [lap(50_000), lap(60_000)] })).await;
    for result in response["results"].as_array().unwrap() {
        assert_eq!(result["status"], "error");
        assert!(result["id"].is_string());
    }
    let (status, _) = post(&app, "/laps", &lap(50_000)).await;
    assert_eq!(status, StatusCode::SERVICE_UNAVAILABLE);
}

#[tokio::test]
async fn el_lote_tiene_un_maximo() {
    let laps = vec![json!({}); super::routes::MAX_BATCH + 1];
    let (status, _) = post(&app(), "/sync/batch", &json!({ "laps": laps })).await;
    assert_eq!(status, StatusCode::PAYLOAD_TOO_LARGE);
}

#[tokio::test]
async fn el_leaderboard_devuelve_puntos_y_un_cursor_reutilizable() {
    let app = app();
    post(&app, "/laps", &lap(50_000)).await;
    let (status, board) = get(&app, "/leaderboard?track_id=aldea-nevada").await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(board["entries"][0]["points"], 25);

    let cursor = board["server_time"].as_str().unwrap();
    let uri = format!("/leaderboard?track_id=aldea-nevada&updated_after={cursor}");
    let (_, unchanged) = get(&app, &uri).await;
    assert_eq!((&unchanged["changed"], &unchanged["entries"]), (&json!(false), &json!([])));
}

#[tokio::test]
async fn las_consultas_mal_formadas_dan_400() {
    for uri in ["/leaderboard", "/leaderboard?track_id=x&updated_after=ayer"] {
        let (status, error) = get(&app(), uri).await;
        assert_eq!((status, &error["code"]), (StatusCode::BAD_REQUEST, &json!("invalid_query")));
    }
}
