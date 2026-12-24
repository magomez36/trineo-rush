//! Capa de persistencia: traduce el puerto del negocio a SQL.
//!
//! Garantiza atomicidad y consistencia, pero no decide reglas: no sabe de
//! puntos, de tiempos mínimos ni de si un UUID repetido es un reintento.

mod pg_race_repository;

pub use pg_race_repository::PgRaceRepository;
