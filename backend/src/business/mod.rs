//! Capa de negocio: las reglas de la carrera y nada más.
//!
//! No conoce HTTP ni SQL (`architecture_test.rs` lo comprueba). Por eso las
//! reglas se prueban en milisegundos con un repositorio en memoria, y cambiar de
//! framework o de base de datos no puede alterarlas.

mod model;
mod repository;
mod service;

#[cfg(test)]
pub mod memory;
#[cfg(test)]
mod tests;

pub use model::{Lap, Leaderboard, RuleViolation, Standing, StoredLap};
pub use repository::{InsertOutcome, RaceRepository, RepositoryError, TrackBests};
pub use service::{RaceService, Registered, ServiceError};
