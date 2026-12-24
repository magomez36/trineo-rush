# Validación para las tiendas

**Esto no garantiza la aprobación** en App Store ni en Google Play. Es un
análisis automático del código y la configuración; las tiendas revisan además la
ficha, la cuenta y la app en funcionamiento.

**La versión de iOS no se ha compilado ni probado**: hace falta una Mac con
Xcode. Lo de App Store se revisó solo leyendo archivos.

| | |
|---|---|
| Fecha | 24 de diciembre de 2026 |
| Herramienta | `app-store-compliance`, versión 2.6.0, commit `213b238ee09dbae7cc279fdb75a9374effe4a9ed` |
| Alcance | `mobile/` |
| Resultado | Antes: **BLOCKED**, 1 crítico. Después: **CLEAR**, 0 críticos, 4 altos y 2 medios |

## Comando

Se leyó el script antes de usarlo y se ejecutó directamente desde una copia
temporal. No se instaló su hook ni su plugin.

```bash
bash <herramienta>/agent-os/hooks/app-store-compliance-guard.sh <repo>/mobile
```

Requiere `python3` y, para revisar el JavaScript, `BABEL_PARSER_DIR` apuntando a
`@babel/parser`. Sin ellos funciona, pero omite comprobaciones y lo avisa. En
Windows, `python3` fue un enlace temporal a `python`.

Las salidas siguientes son reales, con dos cambios: la ruta local se sustituyó
por `<repo>` y se recortó el calendario legal.

## Antes

```text
== App Store Compliance Guard ==
Project. <repo>/mobile
Rule pack. v2.6.0. Its 122 dated sources were verified between 2026-07-13 and 2026-12-23 (newest 1 days ago). The checks run against this dated snapshot, not the live guideline pages.
Rule pack. 1 of 122 dated sources were last verified more than 60 days ago, so their rules may have changed since. Each one carries its date as verified_on in data/regulatory-deadlines.json.
Platforms. iOS=1 Android=1 Web=1
Frameworks. Flutter=1 ReactNative/Expo=0 Ionic/Capacitor/Cordova=0 Unity=0 MAUI=0 Tauri=0 KotlinMultiplatform=0

  [CRITICAL] FLUTTER-PRIVACY-MANIFEST-MISSING  Flutter plugins that touch required-reason APIs but no PrivacyInfo.xcprivacy anywhere in the project
      fix. Add an app-level PrivacyInfo.xcprivacy AND confirm each Flutter plugin ships its own (permission_handler, image_picker, and most first-party plugins added theirs from Flutter 3.19+). A missing plugin-level manifest is invisible to Apple's aggregator unless the app manifest also declares that plugin's reason codes. This check only runs against an iOS target.
  [HIGH]     APPLE-5.1.1-MISSING-PRIVACY-POLICY  No privacy policy reference found in sources
      fix. Publish a privacy policy, link it in App Store Connect, and reach it from inside the app.
  [HIGH]     APPLE-EXPORT-COMPLIANCE-MISSING  ITSAppUsesNonExemptEncryption not set
      fix. Set it in Info.plist or the build stalls in Missing Compliance and never reaches review.
  [HIGH]     APPLE-PRIVACY-NUTRITION-LABELS  Missing Privacy Nutrition Labels data type declarations
      file. assets/game/game.js:4037
      fix. Update the app privacy manifest (PrivacyInfo.xcprivacy) with NSPrivacyCollectedDataTypes and complete corresponding Nutrition Labels in App Store Connect.
  [HIGH]     ANDROID-R8-OPTIMIZATION-MISSING  No release build type with minifyEnabled true
      fix. Enable R8 (isMinifyEnabled = true, isShrinkResources = true) in the release build type before 15 February 2027.
  [HIGH]     GOOGLE-MISSING-PRIVACY-POLICY  No privacy policy reference found
      fix. Publish a privacy policy and set its URL in the Play Console store listing.
  [MEDIUM]   APPLE-2.3-AGE-RATING-2026  Verify the 2026 age rating questionnaire
      fix. Answer the updated age rating questions (13 plus, 16 plus, 18 plus) in App Store Connect.
  [MEDIUM]   GOOGLE-12-TESTER-RULE  Verify the closed testing requirement
      fix. A new personal account needs 12 testers over 14 consecutive days before production.

Manual checks for this project. Not attested. The scan proves code, config and manifests only. It cannot prove a working demo account, a live backend, review notes, screenshots of this build, account deletion on a real device, privacy labels that match runtime, or an in-app purchase the reviewer can reach. Copy templates/app-review-readiness.json to the app folder and record each one.

[… calendario legal por países, igual en ambas ejecuciones: recortado …]

Summary. critical=1 high=5 medium=2
Coverage. complete ios=1 android=1 web=1
Scan time. 41s
Reference. docs/ in the app-store-compliance repo, and data/rejection-patterns.json

BLOCKED. 1 critical rejection risk(s) above. Fix them, or set APP_STORE_GUARD_OK=1 to override.
Next. Fix each [CRITICAL] line using its fix. line, then run the same command again.
código de salida: 2
```

## Después

```text
== App Store Compliance Guard ==
Project. <repo>/mobile
Rule pack. v2.6.0. Its 122 dated sources were verified between 2026-07-13 and 2026-12-23 (newest 1 days ago). The checks run against this dated snapshot, not the live guideline pages.
Rule pack. 1 of 122 dated sources were last verified more than 60 days ago, so their rules may have changed since. Each one carries its date as verified_on in data/regulatory-deadlines.json.
Platforms. iOS=1 Android=1 Web=1
Frameworks. Flutter=1 ReactNative/Expo=0 Ionic/Capacitor/Cordova=0 Unity=0 MAUI=0 Tauri=0 KotlinMultiplatform=0

  [HIGH]     APPLE-5.1.1-MISSING-PRIVACY-POLICY  No privacy policy reference found in sources
      fix. Publish a privacy policy, link it in App Store Connect, and reach it from inside the app.
  [HIGH]     APPLE-EXPORT-COMPLIANCE-MISSING  ITSAppUsesNonExemptEncryption not set
      fix. Set it in Info.plist or the build stalls in Missing Compliance and never reaches review.
  [HIGH]     ANDROID-R8-OPTIMIZATION-MISSING  No release build type with minifyEnabled true
      fix. Enable R8 (isMinifyEnabled = true, isShrinkResources = true) in the release build type before 15 February 2027.
  [HIGH]     GOOGLE-MISSING-PRIVACY-POLICY  No privacy policy reference found
      fix. Publish a privacy policy and set its URL in the Play Console store listing.
  [MEDIUM]   APPLE-2.3-AGE-RATING-2026  Verify the 2026 age rating questionnaire
      fix. Answer the updated age rating questions (13 plus, 16 plus, 18 plus) in App Store Connect.
  [MEDIUM]   GOOGLE-12-TESTER-RULE  Verify the closed testing requirement
      fix. A new personal account needs 12 testers over 14 consecutive days before production.

Manual checks for this project. Not attested. The scan proves code, config and manifests only. It cannot prove a working demo account, a live backend, review notes, screenshots of this build, account deletion on a real device, privacy labels that match runtime, or an in-app purchase the reviewer can reach. Copy templates/app-review-readiness.json to the app folder and record each one.

[… calendario legal por países, igual en ambas ejecuciones: recortado …]

Summary. critical=0 high=4 medium=2
Coverage. complete ios=1 android=1 web=1
Scan time. 41s
Reference. docs/ in the app-store-compliance repo, and data/rejection-patterns.json

CLEAR. 0 critical risks in the code scan. Read any [HIGH] and [MEDIUM] lines above, then walk docs/PRE-SUBMISSION-CHECKLIST.md for the account and listing checks a scan cannot see.
código de salida: 0
```

El análisis se repitió el mismo día tras cambiar el icono y el nombre interno de
iOS (`CFBundleName`): dio la misma salida, con 0 críticos.

## App Store

### Corregido

| Hallazgo | Cambio |
|---|---|
| **Crítico** · `FLUTTER-PRIVACY-MANIFEST-MISSING` | Se creó `ios/Runner/PrivacyInfo.xcprivacy` y se añadió a los recursos del proyecto de Xcode. Declara el uso de `UserDefaults`, donde se guarda la URL del servidor. Los tres plugins con código de iOS (`sqflite`, `shared_preferences` y `webview_flutter`) ya traen el suyo |
| Alto · `APPLE-PRIVACY-NUTRITION-LABELS` | El mismo archivo declara los datos de juego que se envían: sin vincular a una persona y sin seguimiento. Falta rellenar lo mismo en App Store Connect |
| Revisión manual | El icono de Flutter se cambió por uno propio, en todos los tamaños y sin canal alfa. El nombre visible es «Trineo Rush» |

### Pendiente

| Hallazgo | Qué falta |
|---|---|
| Alto · `APPLE-5.1.1-MISSING-PRIVACY-POLICY` | Publicar una política de privacidad y enlazarla en la ficha y dentro de la app. Necesita un responsable y un contacto reales |
| Alto · `APPLE-EXPORT-COMPLIANCE-MISSING` | Declarar `ITSAppUsesNonExemptEncryption`. La app solo usa HTTPS estándar, así que lo esperable es `false`, pero es una declaración legal de quien publica |
| Medio · `APPLE-2.3-AGE-RATING-2026` | Responder el cuestionario de edad |
| Revisión manual | Compilar y probar en iOS; el proyecto de Xcode se editó sin poder abrirlo |
| Revisión manual | Cuenta de desarrollador, firma, capturas y un backend público con HTTPS para quien revise la app |

## Google Play

### Corregido

La herramienta no encontró críticos de Android.

| Hallazgo | Cambio |
|---|---|
| Revisión manual | El icono de Flutter se cambió por uno propio y adaptable, con versión monocroma. El nombre visible es «Trineo Rush» |

### Pendiente

| Hallazgo | Qué falta |
|---|---|
| Alto · `GOOGLE-MISSING-PRIVACY-POLICY` | La misma política de privacidad, con su URL en Play Console |
| Medio · `GOOGLE-12-TESTER-RULE` | Una cuenta personal nueva necesita 12 probadores durante 14 días seguidos |
| Revisión manual | **Firmar con una clave propia.** El release usa la clave de depuración y Play no la acepta |
| Revisión manual | Subir un App Bundle: `flutter build appbundle --release` |
| Revisión manual | Rellenar «Seguridad de los datos» y el público objetivo. Si incluye niños, se aplica la política de Familias |
| Revisión manual | Un backend público con HTTPS: el release no acepta otro |

### Falso positivo

`ANDROID-R8-OPTIMIZATION-MISSING` sigue en la salida porque el script busca
`minifyEnabled` en el archivo de Gradle del proyecto. Flutter activa R8 por su
cuenta en release: el build genera
`build/app/outputs/mapping/release/mapping.txt`. No hace falta cambiar nada.

## Comprobado aparte en el APK release

- Apunta a la API 36 de Android y admite desde la 24.
- El único permiso del sistema que pide es `INTERNET`.
- Solo permite tráfico sin cifrar hacia `127.0.0.1`, para el juego incluido.
