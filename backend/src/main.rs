//! Raíz de composición: el único lugar que conoce las tres capas a la vez.
//!
//! presentation -> business <- persistence

mod business;
mod persistence;
mod presentation;

#[cfg(test)]
mod architecture_test;

use std::sync::Arc;
use std::time::Duration;

use sqlx::postgres::PgPoolOptions;
use tracing_subscriber::EnvFilter;

use business::RaceService;
use persistence::PgRaceRepository;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt()
        .with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into()))
        .init();

    let database_url = std::env::var("DATABASE_URL").map_err(|_| "falta DATABASE_URL")?;
    let bind_addr = std::env::var("BIND_ADDR").unwrap_or_else(|_| "0.0.0.0:8080".into());

    // Menos que los 10 s que espera la app: si la base cae, debe recibir un
    // 'error' por vuelta y no quedarse sin respuesta.
    let pool =
        PgPoolOptions::new().acquire_timeout(Duration::from_secs(3)).connect(&database_url).await?;
    sqlx::migrate!().run(&pool).await?;

    let service = Arc::new(RaceService::new(PgRaceRepository::new(pool)));
    let listener = tokio::net::TcpListener::bind(&bind_addr).await?;
    tracing::info!(%bind_addr, "Trineo Rush escuchando");
    axum::serve(listener, presentation::router(service)).await?;
    Ok(())
}
