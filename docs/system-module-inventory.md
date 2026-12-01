# Inventarul verificabil al modulelor

Inspecție statică AST și citirea fluxurilor active, 24 noiembrie 2026, branch `integration/artiom-ilie-ema-ui`. [Arhitectura completă](system-architecture.md).

**Domeniu:** 65 fișiere Python în pachet (inclusiv 6 `__init__.py`), 7 scripturi Python root și 3 launchere PowerShell: 75 fișiere. Testele, notebookurile, configurațiile și modelele sunt resurse separate, nu module runtime suplimentare în acest total.

**Interpretare:** „Depinde de” și „Utilizat de” descriu importuri locale confirmate în cele 72 fișiere Python inspectate, inclusiv importuri leneșe și de compatibilitate; nu includ toate testele, apelurile din shell sau importurile rezolvate dinamic. Absența unui consumator nu înseamnă modul neimplementat. „Apelare / stare” precizează contextul runtime real. Simbolurile sunt definițiile publice top-level din fișier, nu fiecare metodă/helper. Importurile externe și disponibilitatea bibliotecilor sunt documentate în arhitectura principală.

## `src/audience_analysis/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/__main__.py`

- **Rol:** Rutare moduri CLI/REAL/DEMO si consola mov.

- **Intrare:** Argumente CLI. **Ieșire:** UI / analiza / ajutor / cod iesire.

- **Apelare / stare:** python -m audience_analysis; implementat, mod explicit.

- **Simboluri:** [`main`](../src/audience_analysis/__main__.py#L46)

- **Depinde de:** [audience_analysis.ai.fake_predictor](../src/audience_analysis/ai/fake_predictor.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.pipeline](../src/audience_analysis/pipeline.py), [audience_analysis.terminal](../src/audience_analysis/terminal.py), [audience_analysis.ui.demo_engine](../src/audience_analysis/ui/demo_engine.py), [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/ai/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/ai/cli.py`

- **Rol:** CLI P1 independent de captura si UI.

- **Intrare:** check-data / inspect-model / predict-cache / compare. **Ieșire:** JSON status/rezultate; raport comparatie.

- **Apelare / stare:** audience-ai sau python -m audience_analysis.ai.cli.

- **Simboluri:** [`main`](../src/audience_analysis/ai/cli.py#L7)

- **Depinde de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.ai.evaluation](../src/audience_analysis/ai/evaluation.py), [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/ai/data.py`

- **Rol:** Validare manifest, cache NPZ si secvente pregatite.

- **Intrare:** Manifest, frames_bgr sau cache, SequenceConfig. **Ieșire:** PreparedSequence / records / iterator split.

- **Apelare / stare:** RealPredictor si CLI/offline; prepare_sequence reutilizeaza P2.

- **Simboluri:** [`validate_model_sequence`](../src/audience_analysis/ai/data.py#L15), [`load_training_manifest`](../src/audience_analysis/ai/data.py#L22), [`prepare_sequence`](../src/audience_analysis/ai/data.py#L56), [`load_prepared_sequence`](../src/audience_analysis/ai/data.py#L65), [`iter_samples`](../src/audience_analysis/ai/data.py#L74)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py)

- **Utilizat de:** [audience_analysis.ai.cli](../src/audience_analysis/ai/cli.py), [audience_analysis.ai.models](../src/audience_analysis/ai/models.py), [audience_analysis.ai.package](../src/audience_analysis/ai/package.py), [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py)

## `src/audience_analysis/ai/evaluation.py`

- **Rol:** Comparare R0/R1/R2 si alegere pe validation.

- **Intrare:** Labels/predictii/date furnizate. **Ieșire:** Rapoarte si selectie explicita pe validation.

- **Apelare / stare:** ai.cli compare / API offline; fara antrenare implicita.

- **Simboluri:** [`majority_class`](../src/audience_analysis/ai/evaluation.py#L7), [`compare_models`](../src/audience_analysis/ai/evaluation.py#L14), [`choose_on_validation`](../src/audience_analysis/ai/evaluation.py#L33)

- **Depinde de:** [audience_analysis.metrics](../src/audience_analysis/metrics.py)

- **Utilizat de:** [audience_analysis.ai.cli](../src/audience_analysis/ai/cli.py)

## `src/audience_analysis/ai/fake_predictor.py`

- **Rol:** Predictor determinist de simulare.

- **Intrare:** PreparedSequence conform SequenceConfig. **Ieșire:** ModelOutput is_demo=true.

- **Apelare / stare:** Numai --demo / exemple / teste; fara fallback REAL.

- **Simboluri:** [`FakePredictor`](../src/audience_analysis/ai/fake_predictor.py#L5)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py), [audience_analysis.examples.p1_predictor_demo](../src/audience_analysis/examples/p1_predictor_demo.py), [audience_analysis.examples.p2_engine_demo](../src/audience_analysis/examples/p2_engine_demo.py)

## `src/audience_analysis/ai/models.py`

- **Rol:** Fabrici model P1 mean/GRU, optional multi-head.

- **Intrare:** Arhitectura, hidden_size, dimensions. **Ieșire:** EngagementModel sau MultiHeadModel.

- **Apelare / stare:** ai.package -> build_model; reuse models.py, pretrained=false.

- **Simboluri:** [`build_model`](../src/audience_analysis/ai/models.py#L5), [`build_baseline`](../src/audience_analysis/ai/models.py#L30), [`build_temporal`](../src/audience_analysis/ai/models.py#L34)

- **Depinde de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.models](../src/audience_analysis/models.py)

- **Utilizat de:** [audience_analysis.ai.package](../src/audience_analysis/ai/package.py)

## `src/audience_analysis/ai/package.py`

- **Rol:** Format local versionat si integritate model.

- **Intrare:** manifest.json + weights.pt sau model furnizat pentru export. **Ieșire:** LoadedModel / logits / pachet exportat.

- **Apelare / stare:** RealPredictor -> load_package; CPU weights_only; dovezi declarate in manifest.

- **Simboluri:** [`sha256`](../src/audience_analysis/ai/package.py#L11), [`is_hash`](../src/audience_analysis/ai/package.py#L15), [`validate_manifest`](../src/audience_analysis/ai/package.py#L19), [`LoadedModel`](../src/audience_analysis/ai/package.py#L43), [`load_package`](../src/audience_analysis/ai/package.py#L55), [`export_package`](../src/audience_analysis/ai/package.py#L70)

- **Depinde de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.ai.models](../src/audience_analysis/ai/models.py), [audience_analysis.config](../src/audience_analysis/config.py)

- **Utilizat de:** [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py)

## `src/audience_analysis/ai/predictor.py`

- **Rol:** Predictor ML reutilizabil, fara I/O video.

- **Intrare:** Pachet P1 valid si PreparedSequence. **Ieșire:** ModelOutput niveluri 0-3 sau ModelUnavailableError.

- **Apelare / stare:** InferenceWorker.predict; geometria nu depinde de ponderile lui.

- **Simboluri:** [`ModelUnavailableError`](../src/audience_analysis/ai/predictor.py#L10), [`RealPredictor`](../src/audience_analysis/ai/predictor.py#L14)

- **Depinde de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.ai.package](../src/audience_analysis/ai/package.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.ai.cli](../src/audience_analysis/ai/cli.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py)

## `src/audience_analysis/ai/visual_orientation.py`

- **Rol:** Estimator experimental de aliniere geometrica.

- **Intrare:** OrientationObservation si referinta/calibrare/config. **Ieșire:** OrientationResult 0-100 sau None; coverage/status/version.

- **Apelare / stare:** FacialAnalysisSession; fara inferenta noua, validated_for_attention=false.

- **Simboluri:** [`finite`](../src/audience_analysis/ai/visual_orientation.py#L15), [`delta`](../src/audience_analysis/ai/visual_orientation.py#L19), [`OrientationConfig`](../src/audience_analysis/ai/visual_orientation.py#L24), [`OrientationObservation`](../src/audience_analysis/ai/visual_orientation.py#L61), [`OrientationReference`](../src/audience_analysis/ai/visual_orientation.py#L95), [`OrientationResult`](../src/audience_analysis/ai/visual_orientation.py#L112), [`VisualOrientationEstimator`](../src/audience_analysis/ai/visual_orientation.py#L141)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.orientation_export](../src/audience_analysis/orientation_export.py)

## `src/audience_analysis/app.py`

- **Rol:** Entry point al prototipului desktop.

- **Intrare:** --smoke-test / --screenshot optionale. **Ieșire:** QApplication si legacy_ui.MainWindow.

- **Apelare / stare:** python -m audience_analysis.app / run.ps1; explicit legacy.

- **Simboluri:** [`main`](../src/audience_analysis/app.py#L8)

- **Depinde de:** [audience_analysis.legacy_ui](../src/audience_analysis/legacy_ui.py), [audience_analysis.qt](../src/audience_analysis/qt.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/calibration.py`

- **Rol:** Profil neutru, baseline ochi, praguri EAR, provenienta.

- **Intrare:** Observatii neutre / EAR deschis-inchis / profil JSON. **Ieșire:** CalibrationManager, estimatori si profil serializabil.

- **Apelare / stare:** CLI / geometrie / dashboard / freeze; fara optimizare V.

- **Simboluri:** [`CalibrationManager`](../src/audience_analysis/calibration.py#L13)

- **Depinde de:** [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py)

- **Utilizat de:** [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [calibrate_session](../calibrate_session.py), [run_validation](../run_validation.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/config.py`

- **Rol:** Configuratia secventelor si identitatea preprocesarii.

- **Intrare:** Parametri / JSON demo / PreparedSequence. **Ieșire:** SequenceConfig, preprocessing_id, validare.

- **Apelare / stare:** Constructor / validate_sequence / load_demo_config; comun runtime.

- **Simboluri:** [`SequenceConfig`](../src/audience_analysis/config.py#L11), [`validate_sequence`](../src/audience_analysis/config.py#L38), [`load_demo_config`](../src/audience_analysis/config.py#L45)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py), [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.ai.fake_predictor](../src/audience_analysis/ai/fake_predictor.py), [audience_analysis.ai.package](../src/audience_analysis/ai/package.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py), [audience_analysis.examples.p1_predictor_demo](../src/audience_analysis/examples/p1_predictor_demo.py), [audience_analysis.examples.p2_engine_demo](../src/audience_analysis/examples/p2_engine_demo.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py)

## `src/audience_analysis/contracts.py`

- **Rol:** Contracte validate comune si protocoale.

- **Intrare:** Identificatori, imagini, secvente, rezultate. **Ieșire:** SourceConfig, FramePacket, PreparedSequence, request/output/result/status.

- **Apelare / stare:** Importat de P1/P2/P3; comun runtime.

- **Simboluri:** [`identifier`](../src/audience_analysis/contracts.py#L12), [`nonnegative`](../src/audience_analysis/contracts.py#L17), [`counter`](../src/audience_analysis/contracts.py#L22), [`validate_levels`](../src/audience_analysis/contracts.py#L27), [`Status`](../src/audience_analysis/contracts.py#L36), [`SourceConfig`](../src/audience_analysis/contracts.py#L51), [`FramePacket`](../src/audience_analysis/contracts.py#L72), [`PreparedSequence`](../src/audience_analysis/contracts.py#L112), [`InferenceRequest`](../src/audience_analysis/contracts.py#L135), [`ModelOutput`](../src/audience_analysis/contracts.py#L161), [`PredictionResult`](../src/audience_analysis/contracts.py#L174), [`SourceStatusEvent`](../src/audience_analysis/contracts.py#L211), [`Predictor`](../src/audience_analysis/contracts.py#L225), [`EngineCommands`](../src/audience_analysis/contracts.py#L229)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.ai.fake_predictor](../src/audience_analysis/ai/fake_predictor.py), [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py), [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.engine.scheduler](../src/audience_analysis/engine/scheduler.py), [audience_analysis.engine.stats](../src/audience_analysis/engine/stats.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py), [audience_analysis.examples.p1_predictor_demo](../src/audience_analysis/examples/p1_predictor_demo.py), [audience_analysis.examples.p2_engine_demo](../src/audience_analysis/examples/p2_engine_demo.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.geometric_api](../src/audience_analysis/geometric_api.py), [audience_analysis.ui.demo_engine](../src/audience_analysis/ui/demo_engine.py), [audience_analysis.ui.history](../src/audience_analysis/ui/history.py), [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py), [audience_analysis.video.sources](../src/audience_analysis/video/sources.py)

## `src/audience_analysis/dashboard_data.py`

- **Rol:** Date dashboard, sesiuni persistente, navigare pentru adnotare.

- **Intrare:** CSV, video explicit optional, marcaje, config/plan. **Ieșire:** DashboardSession, SessionStore, cadre adnotabile / raport.

- **Apelare / stare:** ExperimentalDashboard si CLI; video offline separat de motor.

- **Simboluri:** [`load_rows`](../src/audience_analysis/dashboard_data.py#L19), [`select_interval`](../src/audience_analysis/dashboard_data.py#L30), [`measurement_context`](../src/audience_analysis/dashboard_data.py#L36), [`segments`](../src/audience_analysis/dashboard_data.py#L41), [`with_head_variation`](../src/audience_analysis/dashboard_data.py#L61), [`export_annotations`](../src/audience_analysis/dashboard_data.py#L84), [`validate_annotations`](../src/audience_analysis/dashboard_data.py#L94), [`DashboardSession`](../src/audience_analysis/dashboard_data.py#L107), [`VideoNavigator`](../src/audience_analysis/dashboard_data.py#L176), [`SessionStore`](../src/audience_analysis/dashboard_data.py#L212)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py), [experimental_session](../experimental_session.py), [run_dashboard](../run_dashboard.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/dataset.py`

- **Rol:** Manifest si extragere clipuri pentru cercetarea istorica.

- **Intrare:** CSV manifest, inregistrari autorizate. **Ieșire:** Audit / secvente extrase.

- **Apelare / stare:** experiment audit/prepare; nu citeste surse in RealPredictor.

- **Simboluri:** [`read_manifest`](../src/audience_analysis/dataset.py#L11), [`audit_manifest`](../src/audience_analysis/dataset.py#L45), [`extract_clip`](../src/audience_analysis/dataset.py#L68)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py), [audience_analysis.preprocessing](../src/audience_analysis/preprocessing.py)

- **Utilizat de:** [audience_analysis.experiment](../src/audience_analysis/experiment.py)

## `src/audience_analysis/desktop.py`

- **Rol:** Composition root P1/P2/P3 REAL.

- **Intrare:** Cai model, profil, pachet P1, configuratie orientare. **Ieșire:** QApplication, EngineController si MainWindow.

- **Apelare / stare:** __main__ --ui -> launch; fara sursa implicita.

- **Simboluri:** [`create_real_engine`](../src/audience_analysis/desktop.py#L7), [`launch`](../src/audience_analysis/desktop.py#L42)

- **Depinde de:** [audience_analysis.ai.package](../src/audience_analysis/ai/package.py), [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py), [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py), [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py)

## `src/audience_analysis/engagement.py`

- **Rol:** Contract si placeholder indisponibilitate angajament CLI.

- **Intrare:** Clip / secventa furnizata. **Ieșire:** EngagementResult available=false.

- **Apelare / stare:** UnavailableEngagementPredictor in pipeline; separat de RealPredictor.

- **Simboluri:** [`EngagementResult`](../src/audience_analysis/engagement.py#L7), [`EngagementPredictor`](../src/audience_analysis/engagement.py#L16), [`UnavailableEngagementPredictor`](../src/audience_analysis/engagement.py#L20)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.pipeline](../src/audience_analysis/pipeline.py)

## `src/audience_analysis/engine/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/engine/cli.py`

- **Rol:** Composition root P2 geometric fara widgeturi.

- **Intrare:** --source, model, role/session, profil sau plan, output. **Ieșire:** Status consola, director run, export geometric/orientare.

- **Apelare / stare:** python -m audience_analysis.engine.cli / audience-p2-video.

- **Simboluri:** [`main`](../src/audience_analysis/engine/cli.py#L11)

- **Depinde de:** [audience_analysis.ai.package](../src/audience_analysis/ai/package.py), [audience_analysis.ai.predictor](../src/audience_analysis/ai/predictor.py), [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py), [audience_analysis.video.sources](../src/audience_analysis/video/sources.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/engine/controller.py`

- **Rol:** Control surse, fire, gate, semnale si lifecycle.

- **Intrare:** Comenzi EngineCommands / SourceConfig / factories. **Ieșire:** Signals rezultate/stari/geometrie/run_finished/shutdown.

- **Apelare / stare:** UI sau CLI; QObject in firul Qt principal.

- **Simboluri:** [`EngineController`](../src/audience_analysis/engine/controller.py#L14)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.engine.scheduler](../src/audience_analysis/engine/scheduler.py), [audience_analysis.engine.stats](../src/audience_analysis/engine/stats.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.examples.p2_engine_demo](../src/audience_analysis/examples/p2_engine_demo.py)

## `src/audience_analysis/engine/facial.py`

- **Rol:** Adaptor intre FramePacket P2 si algoritmii P1.

- **Intrare:** FramePacket, GeometryConfig, profil/plan optional. **Ieșire:** FacialFeatureResult si exporturi/run receipts.

- **Apelare / stare:** SourceWorker, aceeasi captura; o instanta MP per run.

- **Simboluri:** [`GeometryConfig`](../src/audience_analysis/engine/facial.py#L29), [`associated_track`](../src/audience_analysis/engine/facial.py#L64), [`FacialAnalysisSession`](../src/audience_analysis/engine/facial.py#L90)

- **Depinde de:** [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py), [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py), [audience_analysis.facial_export](../src/audience_analysis/facial_export.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py), [audience_analysis.orientation_export](../src/audience_analysis/orientation_export.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py), [audience_analysis.video.sources](../src/audience_analysis/video/sources.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

- **Utilizat de:** [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py)

## `src/audience_analysis/engine/scheduler.py`

- **Rol:** Cozi limitate latest + validarea run/ordine.

- **Intrare:** InferenceRequest, activari/expirari/completari. **Ieșire:** Cerere urmatoare / acceptare sau respingere rezultat.

- **Apelare / stare:** SourceWorker submit, InferenceWorker take, controller complete/gate.

- **Simboluri:** [`LatestScheduler`](../src/audience_analysis/engine/scheduler.py#L8), [`ResultGate`](../src/audience_analysis/engine/scheduler.py#L167)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py)

## `src/audience_analysis/engine/stats.py`

- **Rol:** Statistici P2 thread-safe si sumar text.

- **Intrare:** Evenimente frame/submitted/result/reconnect. **Ieșire:** Snapshot per sursa/run si raport.

- **Apelare / stare:** SourceWorker/controller; fara scor de atentie.

- **Simboluri:** [`EngineStats`](../src/audience_analysis/engine/stats.py#L50), [`format_report`](../src/audience_analysis/engine/stats.py#L124)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py)

## `src/audience_analysis/engine/workers.py`

- **Rol:** QThread sursa, QThread unic ML, mailboxuri.

- **Intrare:** SourceConfig, reader/detector/geometry factories, scheduler. **Ieșire:** FramePacket / AnalyzedPreview / features / PredictionResult / status.

- **Apelare / stare:** EngineController; captura/geometrie in SourceWorker, predictor in InferenceWorker.

- **Simboluri:** [`PreviewStore`](../src/audience_analysis/engine/workers.py#L19), [`FeatureStore`](../src/audience_analysis/engine/workers.py#L51), [`SourceWorker`](../src/audience_analysis/engine/workers.py#L69), [`InferenceWorker`](../src/audience_analysis/engine/workers.py#L288)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.engine.scheduler](../src/audience_analysis/engine/scheduler.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py), [audience_analysis.video.sources](../src/audience_analysis/video/sources.py), [audience_analysis.video.tracking](../src/audience_analysis/video/tracking.py)

- **Utilizat de:** [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py)

## `src/audience_analysis/examples/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/examples/p1_predictor_demo.py`

- **Rol:** Exemplu predictor simulat fara motor/video.

- **Intrare:** Secventa NumPy sintetica. **Ieșire:** ModelOutput FakePredictor in consola.

- **Apelare / stare:** python -m audience_analysis.examples.p1_predictor_demo.

- **Simboluri:** [`main`](../src/audience_analysis/examples/p1_predictor_demo.py#L8)

- **Depinde de:** [audience_analysis.ai.fake_predictor](../src/audience_analysis/ai/fake_predictor.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/examples/p2_engine_demo.py`

- **Rol:** Exemplu motor P2 cu surse sintetice.

- **Intrare:** QCoreApplication si FakePredictor. **Ieșire:** Rezultate simulate si oprire cooperativa.

- **Apelare / stare:** python -m audience_analysis.examples.p2_engine_demo.

- **Simboluri:** [`main`](../src/audience_analysis/examples/p2_engine_demo.py#L11)

- **Depinde de:** [audience_analysis.ai.fake_predictor](../src/audience_analysis/ai/fake_predictor.py), [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/experiment.py`

- **Rol:** CLI offline audit/prepare/train/evaluate R0/R1/R2.

- **Intrare:** Manifest/cache, configuratie, argumente explicite. **Ieșire:** Audit, cache NPZ, bundle model, rapoarte.

- **Apelare / stare:** audience-experiment / python -m ...experiment; train explicit, neexecutat aici.

- **Simboluri:** [`write_json`](../src/audience_analysis/experiment.py#L18), [`prepare`](../src/audience_analysis/experiment.py#L24), [`load_cache`](../src/audience_analysis/experiment.py#L49), [`train`](../src/audience_analysis/experiment.py#L55), [`evaluate`](../src/audience_analysis/experiment.py#L129), [`main`](../src/audience_analysis/experiment.py#L164)

- **Depinde de:** [audience_analysis.dataset](../src/audience_analysis/dataset.py), [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py), [audience_analysis.metrics](../src/audience_analysis/metrics.py), [audience_analysis.models](../src/audience_analysis/models.py), [audience_analysis.preprocessing](../src/audience_analysis/preprocessing.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/experimental.py`

- **Rol:** Roluri C/D/V, freeze, hashuri, receipts, comparatii.

- **Intrare:** Profil C, sesiuni D, model, mediu/cod, observatii V. **Ieșire:** FrozenExperiment / receipt / comparatii / conditii.

- **Apelare / stare:** CLI, geometrie si dashboard; guards experimentale.

- **Simboluri:** [`validate_role_id`](../src/audience_analysis/experimental.py#L19), [`digest`](../src/audience_analysis/experimental.py#L27), [`measurement_digest`](../src/audience_analysis/experimental.py#L31), [`event_digest`](../src/audience_analysis/experimental.py#L36), [`file_digest`](../src/audience_analysis/experimental.py#L44), [`code_version`](../src/audience_analysis/experimental.py#L51), [`environment_versions`](../src/audience_analysis/experimental.py#L71), [`FrozenExperiment`](../src/audience_analysis/experimental.py#L79), [`make_receipt`](../src/audience_analysis/experimental.py#L184), [`check_receipt`](../src/audience_analysis/experimental.py#L201), [`check_evaluation_data`](../src/audience_analysis/experimental.py#L208), [`validate_conditions`](../src/audience_analysis/experimental.py#L225), [`read_conditions`](../src/audience_analysis/experimental.py#L239), [`export_conditions`](../src/audience_analysis/experimental.py#L246), [`manual_absence_report`](../src/audience_analysis/experimental.py#L255), [`compare_sessions`](../src/audience_analysis/experimental.py#L262)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [audience_analysis.validation](../src/audience_analysis/validation.py), [calibrate_session](../calibrate_session.py), [experimental_session](../experimental_session.py), [run_validation](../run_validation.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/eye_features.py`

- **Rol:** EAR si pozitie iris in reper local, left/right subiect.

- **Intrare:** FaceLandmarks, (width,height), baseline / ocluzii optionale. **Ieșire:** EyesResult / EyeFeatures, disponibilitate si motiv.

- **Apelare / stare:** EyeFeaturesEstimator.estimate; reutilizeaza landmarks.

- **Simboluri:** [`EyeFeatures`](../src/audience_analysis/eye_features.py#L25), [`EyesResult`](../src/audience_analysis/eye_features.py#L38), [`eye_aspect_ratio`](../src/audience_analysis/eye_features.py#L62), [`EyeFeaturesEstimator`](../src/audience_analysis/eye_features.py#L73), [`draw_eye_features`](../src/audience_analysis/eye_features.py#L175)

- **Depinde de:** [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py)

- **Utilizat de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py), [audience_analysis.vision](../src/audience_analysis/vision.py), [test_face_landmarker](../test_face_landmarker.py)

## `src/audience_analysis/face_landmarker.py`

- **Rol:** Wrapper MediaPipe Tasks si utilitare foto.

- **Intrare:** BGR uint8, .task, timestamp VIDEO. **Ieșire:** LandmarkerResult: landmarks/blendshapes/matrice.

- **Apelare / stare:** FaceLandmarker.process/process_video; activ geometrie si foto.

- **Simboluri:** [`FaceLandmarkerError`](../src/audience_analysis/face_landmarker.py#L8), [`Landmark`](../src/audience_analysis/face_landmarker.py#L13), [`Blendshape`](../src/audience_analysis/face_landmarker.py#L20), [`FaceLandmarks`](../src/audience_analysis/face_landmarker.py#L26), [`LandmarkerResult`](../src/audience_analysis/face_landmarker.py#L33), [`validate_bgr`](../src/audience_analysis/face_landmarker.py#L37), [`FaceLandmarker`](../src/audience_analysis/face_landmarker.py#L43), [`load_image`](../src/audience_analysis/face_landmarker.py#L126), [`draw_landmarks`](../src/audience_analysis/face_landmarker.py#L139), [`save_image`](../src/audience_analysis/face_landmarker.py#L152)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py), [audience_analysis.vision](../src/audience_analysis/vision.py), [calibrate_session](../calibrate_session.py), [test_face_landmarker](../test_face_landmarker.py)

## `src/audience_analysis/facial_export.py`

- **Rol:** Writer CSV incremental comun.

- **Intrare:** VideoMeasurement, TemporalUpdate, metadata source/run/track. **Ieșire:** measurements.csv, temporal.csv, blinks.csv.

- **Apelare / stare:** FacialCSVExport.write; motor P2 si standalone.

- **Simboluri:** [`FacialCSVExport`](../src/audience_analysis/facial_export.py#L16)

- **Depinde de:** [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

- **Utilizat de:** [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

## `src/audience_analysis/facial_features.py`

- **Rol:** DTO geometrie si pereche imagine-rezultat validata.

- **Intrare:** Measurement, temporal, asociere, calibrare, overlay, orientare. **Ieșire:** FaceOverlay, FacialFeatureResult, AnalyzedPreview.

- **Apelare / stare:** SourceWorker / FacialAnalysisSession -> UI; runtime integrat.

- **Simboluri:** [`FaceOverlay`](../src/audience_analysis/facial_features.py#L12), [`FacialFeatureResult`](../src/audience_analysis/facial_features.py#L26), [`AnalyzedPreview`](../src/audience_analysis/facial_features.py#L74)

- **Depinde de:** [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

- **Utilizat de:** [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py)

## `src/audience_analysis/geometric_api.py`

- **Rol:** Payloaduri serializabile de predare geometrie/temporal.

- **Intrare:** VideoMeasurement / TemporalUpdate si identificatori. **Ieșire:** dict JSON-serializabil cu availability, unitati si interpretare.

- **Apelare / stare:** API disponibil si testat; nu apelat direct de desktopul integrat.

- **Simboluri:** [`observation_payload`](../src/audience_analysis/geometric_api.py#L9), [`temporal_payload`](../src/audience_analysis/geometric_api.py#L27)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/head_pose.py`

- **Rol:** Separare rotatie prin SVD si unghiuri calibrabile.

- **Intrare:** Matrice faciala 4x4, referinta neutra optionala. **Ieșire:** HeadPose yaw/pitch/roll in grade, valid/reason.

- **Apelare / stare:** HeadPoseEstimator.estimate; activ geometrie.

- **Simboluri:** [`HeadPose`](../src/audience_analysis/head_pose.py#L14), [`extract_rotation`](../src/audience_analysis/head_pose.py#L24), [`rotation_angles`](../src/audience_analysis/head_pose.py#L50), [`HeadPoseEstimator`](../src/audience_analysis/head_pose.py#L64), [`draw_head_pose`](../src/audience_analysis/head_pose.py#L99)

- **Depinde de:** [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py)

- **Utilizat de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py), [audience_analysis.vision](../src/audience_analysis/vision.py), [test_face_landmarker](../test_face_landmarker.py)

## `src/audience_analysis/legacy_contracts.py`

- **Rol:** Contractele prototipului anterior.

- **Intrare:** Configuratie, cadre, identificatori/generatie. **Ieșire:** PipelineConfig, SequenceBatch, PredictionResult legacy.

- **Apelare / stare:** Compatibilitate pentru legacy si cercetare; nu contractele P2 actuale.

- **Simboluri:** [`Status`](../src/audience_analysis/legacy_contracts.py#L9), [`PipelineConfig`](../src/audience_analysis/legacy_contracts.py#L34), [`SourceConfig`](../src/audience_analysis/legacy_contracts.py#L60), [`SequenceBatch`](../src/audience_analysis/legacy_contracts.py#L83), [`PredictionResult`](../src/audience_analysis/legacy_contracts.py#L93)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.dataset](../src/audience_analysis/dataset.py), [audience_analysis.experiment](../src/audience_analysis/experiment.py), [audience_analysis.legacy_ui](../src/audience_analysis/legacy_ui.py), [audience_analysis.models](../src/audience_analysis/models.py), [audience_analysis.preprocessing](../src/audience_analysis/preprocessing.py), [audience_analysis.reporting](../src/audience_analysis/reporting.py), [audience_analysis.runtime](../src/audience_analysis/runtime.py)

## `src/audience_analysis/legacy_ui.py`

- **Rol:** Fereastra/carduri/dialog prototip anterior.

- **Intrare:** Runtime si contracte legacy. **Ieșire:** UI veche si loguri SessionLog.

- **Apelare / stare:** app.main / run.ps1; pastrat, nu pornit de --ui.

- **Simboluri:** [`label`](../src/audience_analysis/legacy_ui.py#L34), [`SourceDialog`](../src/audience_analysis/legacy_ui.py#L42), [`VideoCard`](../src/audience_analysis/legacy_ui.py#L78), [`MainWindow`](../src/audience_analysis/legacy_ui.py#L109)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py), [audience_analysis.qt](../src/audience_analysis/qt.py), [audience_analysis.reporting](../src/audience_analysis/reporting.py), [audience_analysis.runtime](../src/audience_analysis/runtime.py)

- **Utilizat de:** [audience_analysis.app](../src/audience_analysis/app.py)

## `src/audience_analysis/metrics.py`

- **Rol:** Metrici de clasificare NumPy.

- **Intrare:** Etichete reale si predictii. **Ieșire:** Accuracy, balanced accuracy, macro-F1, confuzie etc. conform functiei.

- **Apelare / stare:** classification_metrics; evaluare offline, fara sklearn.

- **Simboluri:** [`classification_metrics`](../src/audience_analysis/metrics.py#L4)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.ai.evaluation](../src/audience_analysis/ai/evaluation.py), [audience_analysis.experiment](../src/audience_analysis/experiment.py)

## `src/audience_analysis/model_stats.py`

- **Rol:** Clasificator HF local de expresii, incarcat la cerere.

- **Intrare:** Crop BGR, revizie HF fixata, cache local. **Ieșire:** FrameStatistics: label/confidence/probabilitati.

- **Apelare / stare:** get_statistics_model / predict_bgr; optional CLI, download numai autorizat.

- **Simboluri:** [`ModelStatisticsError`](../src/audience_analysis/model_stats.py#L15), [`FrameStatistics`](../src/audience_analysis/model_stats.py#L20), [`EmotionStatisticsModel`](../src/audience_analysis/model_stats.py#L26), [`get_statistics_model`](../src/audience_analysis/model_stats.py#L82)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.pipeline](../src/audience_analysis/pipeline.py), [audience_analysis.terminal](../src/audience_analysis/terminal.py)

## `src/audience_analysis/models.py`

- **Rol:** Encoder MobileNetV3 inghetat si mean/GRU; predictor legacy.

- **Intrare:** Tensori de cadre / bundle istoric. **Ieșire:** Logits, EngagementModel, bundle sau rezultat legacy.

- **Apelare / stare:** ai.models reutilizeaza EngagementModel; Predictor/save_bundle sunt istorice.

- **Simboluri:** [`EngagementModel`](../src/audience_analysis/models.py#L15), [`save_bundle`](../src/audience_analysis/models.py#L50), [`Predictor`](../src/audience_analysis/models.py#L67)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py), [audience_analysis.preprocessing](../src/audience_analysis/preprocessing.py)

- **Utilizat de:** [audience_analysis.ai.models](../src/audience_analysis/ai/models.py), [audience_analysis.experiment](../src/audience_analysis/experiment.py), [audience_analysis.runtime](../src/audience_analysis/runtime.py)

## `src/audience_analysis/orientation_export.py`

- **Rol:** Sidecar independent pentru indicele vizual.

- **Intrare:** OrientationResult si configuratie. **Ieșire:** visual_orientation.csv/.jsonl, rezumat .json.

- **Apelare / stare:** FacialAnalysisSession -> write/close; implementat local.

- **Simboluri:** [`OrientationExport`](../src/audience_analysis/orientation_export.py#L8)

- **Depinde de:** [audience_analysis.ai.visual_orientation](../src/audience_analysis/ai/visual_orientation.py)

- **Utilizat de:** [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py)

## `src/audience_analysis/pipeline.py`

- **Rol:** CLI incremental imagine/video pentru expresii.

- **Intrare:** Sursa locala, sample_interval, AnalysisPipeline. **Ieșire:** AnalysisResult / frames.csv / windows.csv / summary.json / errors.log.

- **Apelare / stare:** __main__ image/video; alternativa desktopului.

- **Simboluri:** [`FrameResult`](../src/audience_analysis/pipeline.py#L17), [`AnalysisResult`](../src/audience_analysis/pipeline.py#L102), [`AnalysisPipeline`](../src/audience_analysis/pipeline.py#L137), [`analyse_image`](../src/audience_analysis/pipeline.py#L181), [`analyse_video`](../src/audience_analysis/pipeline.py#L196), [`export_reports`](../src/audience_analysis/pipeline.py#L258)

- **Depinde de:** [audience_analysis.engagement](../src/audience_analysis/engagement.py), [audience_analysis.model_stats](../src/audience_analysis/model_stats.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py), [audience_analysis.vision](../src/audience_analysis/vision.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py)

## `src/audience_analysis/preprocessing.py`

- **Rol:** Preprocesare si builder istorice.

- **Intrare:** Cadre BGR, PipelineConfig legacy. **Ieșire:** Cropuri / tensori normalizati / SequenceBatch.

- **Apelare / stare:** dataset/runtime/models/experiment legacy; nu video.preprocessing actual.

- **Simboluri:** [`FacePreprocessor`](../src/audience_analysis/preprocessing.py#L10), [`normalize`](../src/audience_analysis/preprocessing.py#L45), [`SequenceBuilder`](../src/audience_analysis/preprocessing.py#L51)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py)

- **Utilizat de:** [audience_analysis.dataset](../src/audience_analysis/dataset.py), [audience_analysis.experiment](../src/audience_analysis/experiment.py), [audience_analysis.models](../src/audience_analysis/models.py), [audience_analysis.runtime](../src/audience_analysis/runtime.py)

## `src/audience_analysis/qt.py`

- **Rol:** Selectie binding pentru prototip.

- **Intrare:** Biblioteci Qt instalate. **Ieșire:** QtCore/QtGui/QtWidgets; PySide6, fallback PyQt5.

- **Apelare / stare:** app/legacy_ui; noul ui importa direct PySide6.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.app](../src/audience_analysis/app.py), [audience_analysis.legacy_ui](../src/audience_analysis/legacy_ui.py)

## `src/audience_analysis/reporting.py`

- **Rol:** Loguri de sesiune istorice.

- **Intrare:** Evenimente/rezultate legacy. **Ieșire:** SessionLog CSV/JSON.

- **Apelare / stare:** legacy_ui; nu arhiva automata a noului MainWindow.

- **Simboluri:** [`SessionLog`](../src/audience_analysis/reporting.py#L11)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py)

- **Utilizat de:** [audience_analysis.legacy_ui](../src/audience_analysis/legacy_ui.py)

## `src/audience_analysis/runtime.py`

- **Rol:** Captura/inferenta istorica cu proces si cozi.

- **Intrare:** SourceConfig/PipelineConfig legacy, model bundle. **Ieșire:** Cadre si rezultate legacy prin cozi.

- **Apelare / stare:** legacy_ui; alternativa explicita, nu SourceWorker actual.

- **Simboluri:** [`put_latest`](../src/audience_analysis/runtime.py#L24), [`capture_source`](../src/audience_analysis/runtime.py#L40), [`CaptureHandle`](../src/audience_analysis/runtime.py#L115), [`InferenceWorker`](../src/audience_analysis/runtime.py#L143)

- **Depinde de:** [audience_analysis.legacy_contracts](../src/audience_analysis/legacy_contracts.py), [audience_analysis.models](../src/audience_analysis/models.py), [audience_analysis.preprocessing](../src/audience_analysis/preprocessing.py)

- **Utilizat de:** [audience_analysis.legacy_ui](../src/audience_analysis/legacy_ui.py)

## `src/audience_analysis/temporal_analysis.py`

- **Rol:** Agregare temporala, miscare, smoothing, clipiri individuale.

- **Intrare:** VideoMeasurement sau TemporalSample, TemporalConfig. **Ieșire:** TemporalUpdate, ferestre, BlinkEvent, CSV row / comparatie.

- **Apelare / stare:** TemporalAnalyzer.update; activ in geometrie.

- **Simboluri:** [`BlinkThresholds`](../src/audience_analysis/temporal_analysis.py#L12), [`TemporalConfig`](../src/audience_analysis/temporal_analysis.py#L22), [`TemporalSample`](../src/audience_analysis/temporal_analysis.py#L81), [`BlinkEvent`](../src/audience_analysis/temporal_analysis.py#L102), [`TemporalUpdate`](../src/audience_analysis/temporal_analysis.py#L111), [`angular_delta`](../src/audience_analysis/temporal_analysis.py#L122), [`circular_mean`](../src/audience_analysis/temporal_analysis.py#L126), [`TemporalAnalyzer`](../src/audience_analysis/temporal_analysis.py#L171), [`temporal_csv_row`](../src/audience_analysis/temporal_analysis.py#L312), [`compare_blinks`](../src/audience_analysis/temporal_analysis.py#L322)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.facial_export](../src/audience_analysis/facial_export.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [audience_analysis.validation](../src/audience_analysis/validation.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py), [experimental_session](../experimental_session.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/terminal.py`

- **Rol:** Compatibilitate terminal cu progres si statistici optionale.

- **Intrare:** Fisier local, with_model. **Ieșire:** ProcessingReport / text consola.

- **Apelare / stare:** __main__ --terminal; nu motor P2.

- **Simboluri:** [`ProcessingReport`](../src/audience_analysis/terminal.py#L18), [`process_source`](../src/audience_analysis/terminal.py#L29), [`terminal_main`](../src/audience_analysis/terminal.py#L96)

- **Depinde de:** [audience_analysis.model_stats](../src/audience_analysis/model_stats.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py)

## `src/audience_analysis/ui/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/ui/demo_engine.py`

- **Rol:** Scenariu Qt simulat independent de P2.

- **Intrare:** Comenzi start/stop si QTimer. **Ieșire:** Signals rezultate/stari si preview sintetic.

- **Apelare / stare:** Numai --ui-demo; SIMULARE explicita.

- **Simboluri:** [`DemoEngine`](../src/audience_analysis/ui/demo_engine.py#L9)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py)

## `src/audience_analysis/ui/experimental_dashboard.py`

- **Rol:** Dashboard offline QtCharts si adnotare manuala.

- **Intrare:** DashboardSession, CSV, video optional, profil/plan, marcaje. **Ieșire:** Grafice, manual/conditions CSV, sesiuni, rapoarte/comparatii.

- **Apelare / stare:** run_dashboard sau MainWindow.open_dashboard dupa run_finished.

- **Simboluri:** [`display_value`](../src/audience_analysis/ui/experimental_dashboard.py#L22), [`make_chart`](../src/audience_analysis/ui/experimental_dashboard.py#L27), [`ExperimentalDashboard`](../src/audience_analysis/ui/experimental_dashboard.py#L63)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py), [run_dashboard](../run_dashboard.py)

## `src/audience_analysis/ui/history.py`

- **Rol:** Istoric limitat si deduplicat al predictorului P1.

- **Intrare:** PredictionResult. **Ieșire:** Maxim 5000 rezultate, CSV explicit.

- **Apelare / stare:** MainWindow.on_result/export_history; separat de CSV geometric.

- **Simboluri:** [`ResultHistory`](../src/audience_analysis/ui/history.py#L8)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py)

## `src/audience_analysis/ui/main_window.py`

- **Rol:** Formular, control si orchestrare vizuala cu motor injectat.

- **Intrare:** EngineController/DemoEngine, configurare surse, signals. **Ieșire:** Comenzi motor, carduri, istoric, export explicit, dashboard.

- **Apelare / stare:** desktop.launch sau __main__ demo; max 4 surse in formular.

- **Simboluri:** [`MainWindow`](../src/audience_analysis/ui/main_window.py#L18)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [audience_analysis.ui.history](../src/audience_analysis/ui/history.py), [audience_analysis.ui.source_card](../src/audience_analysis/ui/source_card.py)

- **Utilizat de:** [audience_analysis.__main__](../src/audience_analysis/__main__.py), [audience_analysis.desktop](../src/audience_analysis/desktop.py)

## `src/audience_analysis/ui/orientation_trend.py`

- **Rol:** Curba locala a scorului deja calculat.

- **Intrare:** OrientationResult. **Ieșire:** QPainter plot cu goluri None; maxim 240 puncte.

- **Apelare / stare:** SourceCard -> add/clear; nu QtCharts si nu estimator.

- **Simboluri:** [`OrientationTrend`](../src/audience_analysis/ui/orientation_trend.py#L8)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.ui.source_card](../src/audience_analysis/ui/source_card.py)

## `src/audience_analysis/ui/source_card.py`

- **Rol:** Preview sincronizat, rezultate, geometrie, indice vizual.

- **Intrare:** FramePacket/AnalyzedPreview/FacialFeatureResult/PredictionResult. **Ieșire:** Widgeturi si overlay din acelasi cadru.

- **Apelare / stare:** MainWindow; nicio captura sau inferenta in card.

- **Simboluri:** [`number`](../src/audience_analysis/ui/source_card.py#L11), [`SourceCard`](../src/audience_analysis/ui/source_card.py#L15)

- **Depinde de:** [audience_analysis.ui.orientation_trend](../src/audience_analysis/ui/orientation_trend.py)

- **Utilizat de:** [audience_analysis.ui.main_window](../src/audience_analysis/ui/main_window.py)

## `src/audience_analysis/validation.py`

- **Rol:** Evaluare geometrica si evenimente cu referinte optionale.

- **Intrare:** CSV/rows, config, blink events, referinte independente. **Ieșire:** Raport metrici, coverage, scenarii, JSON/CSV, plot optional.

- **Apelare / stare:** evaluate/save_report; CLI si dashboard, nu masurare atentie.

- **Simboluri:** [`canonical_measurements`](../src/audience_analysis/validation.py#L21), [`read_measurements`](../src/audience_analysis/validation.py#L51), [`read_blinks`](../src/audience_analysis/validation.py#L80), [`valid`](../src/audience_analysis/validation.py#L100), [`is_number`](../src/audience_analysis/validation.py#L110), [`data_quality`](../src/audience_analysis/validation.py#L117), [`pair_timestamps`](../src/audience_analysis/validation.py#L145), [`errors`](../src/audience_analysis/validation.py#L158), [`head_metrics`](../src/audience_analysis/validation.py#L165), [`iris_metrics`](../src/audience_analysis/validation.py#L180), [`blink_metrics`](../src/audience_analysis/validation.py#L195), [`valid_intervals`](../src/audience_analysis/validation.py#L211), [`validate_config`](../src/audience_analysis/validation.py#L223), [`covered_blink_metrics`](../src/audience_analysis/validation.py#L265), [`evaluate`](../src/audience_analysis/validation.py#L303), [`save_report`](../src/audience_analysis/validation.py#L371)

- **Depinde de:** [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py)

- **Utilizat de:** [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.geometric_api](../src/audience_analysis/geometric_api.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py), [calibrate_session](../calibrate_session.py), [compare_blinks](../compare_blinks.py), [experimental_session](../experimental_session.py), [run_validation](../run_validation.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/video/__init__.py`

- **Rol:** Marcaj de pachet Python.

- **Intrare:** Import pachet. **Ieșire:** Namespace.

- **Apelare / stare:** Import; fara pipeline propriu sau sursa pornita.

- **Simboluri:** Niciun simbol public top-level; namespace de pachet.

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `src/audience_analysis/video/preprocessing.py`

- **Rol:** YuNet P2, selectare cropuri si prepare_bgr comun.

- **Intrare:** BGR, ONNX local sau casete, SequenceConfig. **Ieșire:** FaceDetection si float32 RGB CHW.

- **Apelare / stare:** SourceWorker / SequenceBuilder / ai.data; nu inferenta ML.

- **Simboluri:** [`prepare_bgr`](../src/audience_analysis/video/preprocessing.py#L14), [`FaceDetection`](../src/audience_analysis/video/preprocessing.py#L27), [`select_faces`](../src/audience_analysis/video/preprocessing.py#L39), [`select_face`](../src/audience_analysis/video/preprocessing.py#L63), [`FaceDetector`](../src/audience_analysis/video/preprocessing.py#L68), [`detect_real_face`](../src/audience_analysis/video/preprocessing.py#L99)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py)

- **Utilizat de:** [audience_analysis.ai.data](../src/audience_analysis/ai/data.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py), [audience_analysis.video.sequences](../src/audience_analysis/video/sequences.py)

## `src/audience_analysis/video/sequences.py`

- **Rol:** Builder temporal per track.

- **Intrare:** FramePacket crop BGR si SequenceConfig. **Ieșire:** PreparedSequence sau None daca fereastra insuficienta.

- **Apelare / stare:** SourceWorker -> add; istoric limitat si selectie pe media_time_s.

- **Simboluri:** [`SequenceBuilder`](../src/audience_analysis/video/sequences.py#L12)

- **Depinde de:** [audience_analysis.config](../src/audience_analysis/config.py), [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.video.preprocessing](../src/audience_analysis/video/preprocessing.py)

- **Utilizat de:** [audience_analysis.desktop](../src/audience_analysis/desktop.py), [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.controller](../src/audience_analysis/engine/controller.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py)

## `src/audience_analysis/video/sources.py`

- **Rol:** Adaptoare fisier/live si cadre demo.

- **Intrare:** SourceConfig locatie explicita. **Ieșire:** (frame_id, media_time_s, BGR), timestamp_source.

- **Apelare / stare:** SourceWorker -> open_real_source; LiveSource are fir intern latest-only.

- **Simboluri:** [`synthetic_frame`](../src/audience_analysis/video/sources.py#L13), [`FileSource`](../src/audience_analysis/video/sources.py#L25), [`redact`](../src/audience_analysis/video/sources.py#L82), [`resolve_source`](../src/audience_analysis/video/sources.py#L88), [`LiveSource`](../src/audience_analysis/video/sources.py#L127), [`open_real_source`](../src/audience_analysis/video/sources.py#L229)

- **Depinde de:** [audience_analysis.contracts](../src/audience_analysis/contracts.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

- **Utilizat de:** [audience_analysis.engine.cli](../src/audience_analysis/engine/cli.py), [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py)

## `src/audience_analysis/video/tracking.py`

- **Rol:** Asociere geometrica greedy IoU.

- **Intrare:** Casete si media_time_s. **Ieșire:** track_ids aliniate si trackuri expirate.

- **Apelare / stare:** SourceWorker -> FaceTracker.update/reset; fara identitate biometrica.

- **Simboluri:** [`iou`](../src/audience_analysis/video/tracking.py#L7), [`FaceTracker`](../src/audience_analysis/video/tracking.py#L25)

- **Depinde de:** Niciun alt modul local prin import direct; biblioteci standard/externe după caz.

- **Utilizat de:** [audience_analysis.engine.workers](../src/audience_analysis/engine/workers.py)

## `src/audience_analysis/video_processor.py`

- **Rol:** Geometrie video standalone si helperi comuni.

- **Intrare:** Sursa explicita pentru VideoProcessor; sau date geometrice pentru measurement. **Ieșire:** VideoMeasurement, VideoSessionReport, FrameClock / adnotari / export.

- **Apelare / stare:** run_video_analysis -> VideoProcessor.run; P2 reutilizeaza numai helperi.

- **Simboluri:** [`VideoMeasurement`](../src/audience_analysis/video_processor.py#L18), [`VideoSessionReport`](../src/audience_analysis/video_processor.py#L53), [`FrameClock`](../src/audience_analysis/video_processor.py#L64), [`measurement`](../src/audience_analysis/video_processor.py#L92), [`annotate_frame`](../src/audience_analysis/video_processor.py#L112), [`VideoProcessor`](../src/audience_analysis/video_processor.py#L141)

- **Depinde de:** [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py), [audience_analysis.facial_export](../src/audience_analysis/facial_export.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py)

- **Utilizat de:** [audience_analysis.engine.facial](../src/audience_analysis/engine/facial.py), [audience_analysis.facial_export](../src/audience_analysis/facial_export.py), [audience_analysis.facial_features](../src/audience_analysis/facial_features.py), [audience_analysis.pipeline](../src/audience_analysis/pipeline.py), [audience_analysis.video.sources](../src/audience_analysis/video/sources.py), [run_video_analysis](../run_video_analysis.py)

## `src/audience_analysis/vision.py`

- **Rol:** Adaptor YuNet/MediaPipe al CLI-ului de expresii.

- **Intrare:** BGR, model .task optional. **Ieșire:** FaceDetection, AttentionEstimate unknown, FacialGeometry.

- **Apelare / stare:** AnalysisPipeline; nu este calea de geometrie P2.

- **Simboluri:** [`FaceDetection`](../src/audience_analysis/vision.py#L12), [`AttentionEstimate`](../src/audience_analysis/vision.py#L19), [`FacialGeometry`](../src/audience_analysis/vision.py#L28), [`YuNetFaceDetector`](../src/audience_analysis/vision.py#L33), [`MediaPipeHeadPose`](../src/audience_analysis/vision.py#L73), [`rotation_to_angles`](../src/audience_analysis/vision.py#L125)

- **Depinde de:** [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py)

- **Utilizat de:** [audience_analysis.pipeline](../src/audience_analysis/pipeline.py)

## `calibrate_session.py`

- **Rol:** CLI creare profil C.

- **Intrare:** Fotografii neutre si/sau CSV EAR deschis/inchis, sesiune C. **Ieșire:** Profil JSON nou.

- **Apelare / stare:** audience-calibrate / python calibrate_session.py.

- **Simboluri:** [`main`](../calibrate_session.py#L6)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `compare_blinks.py`

- **Rol:** CLI comparatie clipiri.

- **Intrare:** CSV automat si manual, toleranta. **Ieșire:** Comparatie temporala si P/R/F1 conform referintelor.

- **Apelare / stare:** python compare_blinks.py; nu adnotare automata ground truth.

- **Simboluri:** [`main`](../compare_blinks.py#L7)

- **Depinde de:** [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `experimental_session.py`

- **Rol:** CLI creare/freeze/comparare sesiuni.

- **Intrare:** CSV/provenienta/profil C/sesiuni D/model/plan. **Ieșire:** SessionStore, plan JSON sau comparatie JSON.

- **Apelare / stare:** audience-session / python experimental_session.py.

- **Simboluri:** [`main`](../experimental_session.py#L8)

- **Depinde de:** [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `run_dashboard.py`

- **Rol:** Entry point dashboard experimental.

- **Intrare:** CSV si session-id optionale / session-root. **Ieșire:** QApplication si ExperimentalDashboard.

- **Apelare / stare:** audience-dashboard / python run_dashboard.py.

- **Simboluri:** [`main`](../run_dashboard.py#L7)

- **Depinde de:** [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.ui.experimental_dashboard](../src/audience_analysis/ui/experimental_dashboard.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `run_validation.py`

- **Rol:** CLI evaluare geometrica offline.

- **Intrare:** CSV/config obligatorii; referinte/blinks/plan/conditions optionale. **Ieșire:** Director nou report.json / metrics.csv / plots optionale.

- **Apelare / stare:** audience-validate / python run_validation.py.

- **Simboluri:** [`main`](../run_validation.py#L7)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.validation](../src/audience_analysis/validation.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `run_video_analysis.py`

- **Rol:** CLI VideoProcessor standalone.

- **Intrare:** Sursa explicita, .task, profil/plan, cai CSV. **Ieșire:** Preview cv2 optional, CSV, raport/provenienta.

- **Apelare / stare:** audience-video / python run_video_analysis.py; alternativa P2.

- **Simboluri:** [`main`](../run_video_analysis.py#L7)

- **Depinde de:** [audience_analysis.calibration](../src/audience_analysis/calibration.py), [audience_analysis.dashboard_data](../src/audience_analysis/dashboard_data.py), [audience_analysis.experimental](../src/audience_analysis/experimental.py), [audience_analysis.temporal_analysis](../src/audience_analysis/temporal_analysis.py), [audience_analysis.validation](../src/audience_analysis/validation.py), [audience_analysis.video_processor](../src/audience_analysis/video_processor.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `test_face_landmarker.py`

- **Rol:** Instrument foto, nu test pytest automat.

- **Intrare:** Fotografie, .task, neutru optional. **Ieșire:** Consola landmarks/pose/eyes si fotografie adnotata.

- **Apelare / stare:** python test_face_landmarker.py --input ...; main explicit.

- **Simboluri:** [`main`](../test_face_landmarker.py#L6)

- **Depinde de:** [audience_analysis.eye_features](../src/audience_analysis/eye_features.py), [audience_analysis.face_landmarker](../src/audience_analysis/face_landmarker.py), [audience_analysis.head_pose](../src/audience_analysis/head_pose.py)

- **Utilizat de:** Niciun importator în cele 72 fișiere; intrare CLI/API/exemplu sau namespace, conform apelării de mai sus.

## `start-desktop.ps1`

- **Intrare:** Parametri Python/Model/OutputDir/OrientationConfig; venv existent.

- **Ieșire / apelare:** Setează PYTHONPATH la worktree; lansează __main__ --ui, fără instalare sau download.

- **Stare:** REAL desktop; .venv-local, .venv sau .venv-completion din părinte; model local sau fallback în părinte.

## `start-analysis.ps1`

- **Intrare:** InputPath/Mode/SampleInterval/Device/OutputDir/PythonPath și AllowModelDownload opțional.

- **Ieșire / apelare:** Lansează __main__ image/video; cere fișier dacă lipsește; director rezultate cu dată.

- **Stare:** CLI expresii; flag explicit de autorizare download; nu desktop.

## `run.ps1`

- **Intrare:** Argumente către aplicația anterioară și venv existent.

- **Ieșire / apelare:** Setează PYTHONPATH și lansează audience_analysis.app.

- **Stare:** Launcher legacy; nu este --ui integrat.
