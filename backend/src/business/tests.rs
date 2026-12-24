use chrono::{DateTime, TimeDelta, Utc};
use uuid::Uuid;

use super::memory::MemoryRepository;
use super::*;

const TRACK: &str = "aldea-nevada";

fn service() -> RaceService<MemoryRepository> {
    RaceService::new(MemoryRepository::default())
}

fn lap(pilot: &str, lap_ms: i64) -> Lap {
    Lap {
        id: Uuid::new_v4(),
        pilot_id: pilot.into(),
        track_id: TRACK.into(),
        lap_ms,
        recorded_at: "2026-12-24T20:00:00.123Z".parse().unwrap(),
    }
}

async fn standings(service: &RaceService<MemoryRepository>) -> Vec<Standing> {
    service.leaderboard(TRACK, None).await.unwrap().standings
}

fn rejection<T: std::fmt::Debug>(result: Result<T, ServiceError>) -> RuleViolation {
    match result.unwrap_err() {
        ServiceError::Rejected(violation) => violation,
        other => panic!("se esperaba un rechazo, llegó {other:?}"),
    }
}

#[tokio::test]
async fn el_minimo_de_40000_ms_es_estricto() {
    let service = service();
    for lap_ms in [-1, 0, 39_000, 40_000] {
        let violation = rejection(service.register_lap(lap("nilo", lap_ms)).await);
        assert_eq!(violation, RuleViolation::LapTooFast { lap_ms, min_exclusive: 40_000 });
    }
    assert!(standings(&service).await.is_empty());
    assert!(service.register_lap(lap("nilo", 40_001)).await.unwrap().created);
}

#[tokio::test]
async fn reintentar_la_misma_vuelta_devuelve_el_resultado_original() {
    let service = service();
    let original = lap("nilo", 50_000);
    let first = service.register_lap(original.clone()).await.unwrap();

    // Mismo instante con más precisión de la que se guarda.
    let mut retry = original;
    retry.recorded_at += TimeDelta::microseconds(456);
    let second = service.register_lap(retry).await.unwrap();

    assert!(first.created && !second.created);
    assert_eq!(first.stored, second.stored);
    assert_eq!(standings(&service).await.len(), 1);
}

#[tokio::test]
async fn un_uuid_con_otros_datos_se_rechaza_y_no_altera_el_original() {
    let service = service();
    let original = lap("nilo", 50_000);
    service.register_lap(original.clone()).await.unwrap();

    let mut other = original.clone();
    other.lap_ms = 45_000;
    assert_eq!(
        rejection(service.register_lap(other).await),
        RuleViolation::DuplicateId(original.id)
    );
    assert_eq!(standings(&service).await[0].best.lap.lap_ms, 50_000);
}

#[tokio::test]
async fn once_pilotos_reciben_los_puntos_de_su_puesto() {
    let service = service();
    // Del más lento al más rápido: el orden de llegada no debe influir.
    for n in (1..=11).rev() {
        service.register_lap(lap(&format!("piloto-{n}"), 50_000 + n * 100)).await.unwrap();
    }

    let actual: Vec<_> = standings(&service)
        .await
        .into_iter()
        .map(|s| (s.position, s.best.lap.pilot_id, s.points))
        .collect();
    let expected: Vec<_> = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1, 0]
        .into_iter()
        .enumerate()
        .map(|(i, points)| (i + 1, format!("piloto-{}", i + 1), points))
        .collect();
    assert_eq!(actual, expected);
}

#[tokio::test]
async fn solo_puntua_el_mejor_tiempo_de_cada_piloto() {
    let service = service();
    for (pilot, ms) in [("nilo", 60_000), ("nilo", 50_000), ("nilo", 55_000), ("bruma", 52_000)] {
        service.register_lap(lap(pilot, ms)).await.unwrap();
    }
    let table = standings(&service).await;
    assert_eq!(table.len(), 2);
    assert_eq!((table[0].best.lap.pilot_id.as_str(), table[0].best.lap.lap_ms), ("nilo", 50_000));
    assert_eq!((table[1].best.lap.pilot_id.as_str(), table[1].points), ("bruma", 18));
}

#[tokio::test]
async fn cada_circuito_puntua_por_separado() {
    let service = service();
    service.register_lap(lap("nilo", 50_000)).await.unwrap();
    let mut elsewhere = lap("bruma", 45_000);
    elsewhere.track_id = "lago-helado".into();
    service.register_lap(elsewhere).await.unwrap();

    let table = standings(&service).await;
    assert_eq!(table.len(), 1);
    assert_eq!((table[0].best.lap.pilot_id.as_str(), table[0].points), ("nilo", 25));
}

#[tokio::test]
async fn en_un_empate_gana_quien_llego_antes() {
    let service = service();
    service.register_lap(lap("zorro", 50_000)).await.unwrap();
    service.register_lap(lap("alce", 50_000)).await.unwrap();
    assert_eq!(standings(&service).await[0].best.lap.pilot_id, "zorro");
}

#[tokio::test]
async fn updated_after_solo_trae_la_tabla_si_cambio() {
    let service = service();
    service.register_lap(lap("nilo", 50_000)).await.unwrap();
    let cursor = service.leaderboard(TRACK, None).await.unwrap().server_time;

    let unchanged = service.leaderboard(TRACK, Some(cursor)).await.unwrap();
    assert!(!unchanged.changed && unchanged.standings.is_empty());

    // Un nuevo líder baja a nilo: su fila también debe llegar.
    service.register_lap(lap("bruma", 45_000)).await.unwrap();
    let changed = service.leaderboard(TRACK, Some(cursor)).await.unwrap();
    assert!(changed.changed);
    let points: Vec<_> = changed.standings.iter().map(|s| s.points).collect();
    assert_eq!(points, [25, 18]);

    // Una vuelta peor no cambia la tabla.
    let cursor = changed.server_time;
    service.register_lap(lap("bruma", 70_000)).await.unwrap();
    assert!(!service.leaderboard(TRACK, Some(cursor)).await.unwrap().changed);
}

#[tokio::test]
async fn la_hora_del_celular_no_afecta_al_cursor() {
    let service = service();
    let cursor = service.leaderboard(TRACK, None).await.unwrap().server_time;
    let mut old = lap("nilo", 50_000);
    old.recorded_at = DateTime::<Utc>::UNIX_EPOCH - TimeDelta::days(365);
    service.register_lap(old).await.unwrap();
    assert!(service.leaderboard(TRACK, Some(cursor)).await.unwrap().changed);
}

#[tokio::test]
async fn los_identificadores_invalidos_se_rechazan() {
    let service = service();
    for bad in ["", "Nilo", "con espacio", "nul\0", &"x".repeat(65)] {
        assert_eq!(
            rejection(service.register_lap(lap(bad, 50_000)).await),
            RuleViolation::InvalidIdentifier("pilot_id")
        );
    }
    assert_eq!(
        rejection(service.leaderboard("", None).await),
        RuleViolation::InvalidIdentifier("track_id")
    );
}
