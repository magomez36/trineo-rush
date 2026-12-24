//! Capa de presentación: traduce HTTP/JSON a llamadas al servicio y de vuelta.
//!
//! Decide códigos de estado y formato, nunca si una vuelta es válida. Así
//! `/laps` y `/sync/batch` no pueden aplicar reglas distintas.

mod dto;
mod error;
mod routes;

pub use routes::router;

#[cfg(test)]
mod tests;
