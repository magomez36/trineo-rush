//! Hace cumplir la regla de dependencias: un import indebido rompe `cargo test`.

use std::fs;
use std::path::Path;

#[test]
fn business_no_depende_de_las_otras_capas() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("src/business");
    let mut checked = 0;
    for entry in fs::read_dir(dir).unwrap() {
        let path = entry.unwrap().path();
        // Falla con una subcarpeta, para no dejarla sin revisar en silencio.
        let source = fs::read_to_string(&path).unwrap();
        for (index, line) in source.lines().enumerate() {
            let code = line.split("//").next().unwrap();
            for forbidden in ["axum", "sqlx", "presentation", "persistence"] {
                assert!(
                    !code.contains(forbidden),
                    "{}:{} usa `{forbidden}`",
                    path.display(),
                    index + 1
                );
            }
        }
        checked += 1;
    }
    assert!(checked > 0);
}
