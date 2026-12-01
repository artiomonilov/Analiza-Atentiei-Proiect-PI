# Contractele mini-template-ului (task 04)

Contractele sunt în `audience_analysis.contracts`, fără Qt, cv2 sau torch. Configurația este în `config.SequenceConfig`. Importurile de pachete `ai`, `video`, `engine`, `ui` nu pornesc lucrători.

| Mesaj | Semnificație |
|---|---|
| SourceConfig | ID local, nume afișat, tip și locație. `demo` este distinct de `file`, `camera`, `network`. |
| FramePacket | BGR uint8 [H,W,3], source/run/frame ID, timp media și casete ale exact aceluiași cadru. Demo-ul nu conține oameni și trimite casete goale. |
| PreparedSequence | float32 [T,3,H,W], RGB, scalat și normalizat deja; sample_times_s strict crescătoare și preprocessing_id. |
| InferenceRequest | source/run/request ID, interval efectiv, moment monotonic al intrării în coadă și secvență independentă de istoric. |
| ModelOutput | Dimensiuni disponibile → niveluri întregi 0–3; versiune și is_demo obligatoriu. |
| PredictionResult | Identitatea cererii, interval, stare, levels/None, versiune, is_demo, așteptare/inferență în ms și eroare opțională. |
| SourceStatusEvent | event_id unic, source/run, stare și mesaj; nu necesită cerere AI. |

`Predictor.predict(PreparedSequence) -> ModelOutput`. Predictorul nu citește surse. `RealPredictor` încarcă o singură dată un pachet P1 local cu configurație, checksum și dovezi declarate de evaluare. La lipsă/incompatibilitate ridică `ModelUnavailableError(status=MODEL_UNAVAILABLE)`; nu trece automat la simulare. Formatul este în `docs/p1-data-model.md`. Ieșirile absente nu sunt inventate și intrarea nu este normalizată din nou.

## Preprocesare și timp

`video.preprocessing.prepare_bgr` redimensionează cu nearest-neighbor NumPy, convertește BGR→RGB, aplică `pixel * scale`, apoi `(pixel - mean) / std`, și transpune HWC→CHW. P1 reutilizează funcția; predictorul nu normalizează a doua oară. Mini-template-ul pregătește întregul cadru exclusiv sintetic. Detecția/decuparea reală sunt puncte explicite de integrare.

Configurația demo implicită: T=4, H=24, W=32, fereastră 0,6 s, pas 0,2 s, scale=1/255, mean=0, std=1. Acestea NU sunt parametri validați pentru un model real. ID-ul preprocesării include un hash al tuturor parametrilor. Pachetul real va furniza propria configurație.

Cadrele sunt selectate după timp, dintr-un deque limitat la 128. Țintele sunt uniform distribuite în fereastră, cu toleranță explicită; cadrele nu sunt duplicate. PreparedSequence copiază și protejează bufferul. Intervalul exportat este primul–ultimul eșantion ales. Timpul media nu măsoară calculele: queue_wait_ms și inference_ms folosesc monotonic.

## Rulări, cozi, oprire

Fiecare pornire/resetare generează un run_id UUID nou. request_id începe de la 0 și crește în rulare; frame_id crește independent. SourceStatusEvent are propriul event_id.

Schedulerul deține mailboxuri protejate de o Condition. Implicit există maximum un pending per sursă, 16 pending global și 16 surse; preluarea alternează sursele. În plus, un singur rezultat AI poate aștepta confirmarea controllerului. `complete(source_id, request_id, run_id=...)` confirmă numai cererea efectiv preluată, fără a atinge alt run. Înlocuirea/expirarea elimină cererile pending; calculul început nu este întrerupt, însă un rezultat expirat este refuzat. Nu există busy-wait sau task_done().

Stop/reset/remove invalidează run_id înaintea următoarelor livrări, elimină coada și preview-ul, semnalizează Event-ul capturii și respinge răspunsurile vechi. ResultGate respinge rezultatele duplicate/învechite, dar acceptă un răspuns valid în curs chiar dacă există o cerere mai nouă în coadă.

Controllerul trăiește în firul principal, fiecare SourceWorker în propriul QThread, iar predictorul este creat o singură dată în QThread-ul AI. Comunicația către controller/UI folosește Signal/Slot. Previzualizarea păstrează un singur FramePacket per sursă într-un depozit protejat, citit prin take_latest_preview. Nu se emite un semnal cu imagine la fiecare cadru.

`shutdown()` este neblocant; finalizarea este anunțată prin shutdown_finished. Nu se folosește terminate() sau wait() nelimitat în UI. Un predictor extern care nu se mai întoarce nu poate fi oprit forțat; UI rămâne în starea de închidere. Integrarea reală trebuie să definească operații limitate temporal (P2-S6.2).

## Stări și istoric

STARTED/INSUFFICIENT_DATA/NO_FACE/END_OF_SOURCE/STOPPED/REMOVED sunt stări tehnice. OK este o predicție validă; ERROR și MODEL_UNAVAILABLE au obligatoriu levels=None. Niciuna dintre erori nu reprezintă nivelul 0.

Istoricul deduplică (source_id, run_id, request_id). CSV păstrează is_demo și celule goale la eroare; nu conține locații de surse. UI arată separat intervalul predicției și previzualizarea curentă. Bannerul de simulare este permanent.

## Cod anterior

Contractele vechi sunt păstrate în `legacy_contracts.py`, iar fereastra anterioară în `legacy_ui.py`; importurile vechilor module/teste au fost ajustate. `python -m audience_analysis.app` rămâne intrarea anterioară, nefolosită de mini-template. Nu există un al doilea proiect sau un al doilea pachet instalabil. Adaptarea codului real la noile contracte rămâne în taskurile P1/P2, nu este activată în această livrare.

## Pipeline CLI experimental

### Contractul integrat P2 / Artiom

`FramePacket` păstrează API-ul pozițional anterior și adaugă la sfârșit
`timestamp_source: str = "unspecified"` și `capture_epoch: int = 0`.
Epoch este nenegativ; originea nu poate fi goală. FileSource folosește
FrameClock/POS_MSEC, cu fallback FPS/30 FPS etichetat. LiveSource folosește
monotonic relativ la run; indexul său este indexul cadrelor livrate, nu indexul
unei înregistrări externe. Timestampurile ms pentru MediaPipe sunt strict
crescătoare. Reconnect mărește capture_epoch, păstrând axa monotonică a runului.

`FacialFeatureResult` din `facial_features.py` este un DTO separat de
ModelOutput: source_id, run_id, frame_index, timestamp_ms, track_id opțional,
capture_epoch, VideoMeasurement, TemporalUpdate, calibration_status și
association_status. `to_dict()` adaugă schema_version=1, availability și unități.
Unghiurile sunt grade în convenția Rz(roll)Ry(yaw)Rx(pitch); EAR este
adimensional, irisul este normalizat în regiunea ochiului. None rămâne None
în JSON și celulă goală în CSV. Nu există levels sau scor de atenție în DTO.

GeometryConfig/FacialAnalysisSession sunt construite per source/run în
SourceWorker, fără VideoCapture sau VideoProcessor.run. Head/eye consumă același
rezultat MediaPipe pe cadrul întreg. Asocierea cu YuNet necesită un candidat
geometric unic; fără `track_id` explicit se acceptă numai o singură față YuNet.
Schimbarea trackului/epochului resetează analiza temporală. O calibrare deja
legată de țintă nu este transferată: noua geometrie rămâne indisponibilă până
la o nouă rulare confirmată de operator. Trackul nu este identitate biometrică.

`EngineController.geometry_ready` livrează cel mai nou DTO; alternativ,
`take_latest_features(source_id)` îl consumă. Geometria și stările workerului
au câte un mailbox și maximum o notificare Qt în așteptare per sursă; stările
tranzitorii se pot comasa. Exportul per cadru este complet și se face în worker.
`model_status_changed` raportează încărcarea P1 sau MODEL_UNAVAILABLE;
`run_finished` raportează inclusiv erorile de cleanup/export după Stop.

FacialCSVExport este comun cu VideoProcessor. Exportul P2 adaugă la schema
VideoMeasurement source_id/run_id/track_id/capture_epoch/association_status,
fără imagini, display_name sau căi de surse. CSV-ul AI PredictionResult rămâne
altă schemă și nu se importă drept măsurători geometrice. Dashboardul întrerupe
curbele și variația capului la schimbarea contextului; refuză asocierea automată
a datelor live cu cadrele unui fișier fără o mapare independentă.

FrozenExperiment schema 1 acceptă acum opțional `pipeline_parameters`:
configurația P2, politica de asociere/track, hashul YuNet și convenția de timp.
Sesiunile D trebuie să aibă aceiași parametri; guardul final îi leagă de receipt.
Un plan P2 necesită comanda P2 și nu poate fi executat de vechiul run_video_analysis.
Profilele/planurile legacy fără acest câmp rămân citibile, dar nu sunt convertite
automat în planuri P2. Modelul/sursa/codul/mediul sunt verificate și la închiderea
runului; o schimbare împiedică scrierea provenienței. Un V oprit înainte de EOF
nu primește receipt de evaluare finală. Hashurile nu demonstrează independența
semantică, consimțământul sau antrenarea unui model.

Consolidare `artiom-branch`: guard-ul `experimental.check_evaluation_data` este apelat și de `validation.evaluate` pentru evaluarea finală, nu doar de CLI/dashboard. Canonicalizarea numericelor, flagurilor, valorilor lipsă și frame_index este comună pentru CSV/snapshot/API. Datele, evenimentele (inclusiv absența unui fișier de evenimente așteptat), rolul, configurația, codul și receiptul trebuie să corespundă. Profilele C pot include `source_materials` cu hashuri/kind, fără nume/căi. Același material cunoscut este refuzat în D/V; re-encodarea și independența semantică nu sunt demonstrate prin hash.

`SessionStore.save(..., include_external_paths=False)` omite implicit căile externe; referința este hashul semantic al măsurătorilor. Legarea locală a videoclipului se reface explicit la adnotare. Opt-in-ul CLI `--include-external-paths` păstrează vechiul comportament pentru operatorul care îl solicită. Snapshoturile vechi sunt citibile; cele noi verifică și integritatea măsurătorilor din manifest. Salvarea refuză date ISO/configurații JSON nefinite înainte de a crea directorul.

CLI-ul de expresii folosește export streaming pentru video, contor global și o singură fereastră în memorie, cu primele maximum 100 de mesaje de eroare reținute și log complet pe disc. `FrameResult.timestamp_origin` documentează POS_MSEC/FPS/estimarea 30 FPS din FrameClock; exporturile nu includ calea absolută a sursei. Programatic, `analyse_video(..., retain_frames=True)` rămâne compatibil cu istoricul complet; nu este recomandat pentru sesiuni nelimitate.

## Predarea geometriei către integrarea viitoare

`geometric_api.observation_payload(VideoMeasurement, source_id=..., run_id=..., session_id=..., calibration_id=None, model_sha256=None)` returnează JSON serializabil versionat (`schema_version=1`, `kind=facial_geometry`). Nu citește surse, nu încarcă modele și nu introduce un scheduler. `measurement` păstrează câmpurile VideoMeasurement, cu timestamp_ms și frame_index întregi nenegativi, flaguri booleene și valori numerice finite sau None. `head_pose_frame` este camera/neutral după head_pose_calibrated, cu convenția existentă RzRyRx și grade. Irisul este normalizat în reperul ochiului, EAR este adimensional; left/right sunt ale subiectului. `timestamp_source` precizează originea temporală; timpii media nu măsoară durata calculelor. Modelul/calibrarea se identifică explicit, fără a deduce identitatea persoanei. Availability contradictorie sau ID-uri lipsă produc ValueError.

`geometric_api.temporal_payload(TemporalUpdate, source_id=..., run_id=..., session_id=...)` păstrează ferestrele, măsurătorile filtrate, evenimentele și contoarele într-un mesaj `kind=temporal_geometry`. Duratele sunt ms, ferestrele configurate sunt s, ratele sunt pe minut de EAR valid suficient de lung. Un contor de fereastră fără niciun eșantion EAR este None, nu zero; `observed_ear_samples` explică disponibilitatea. Totalurile de evenimente confirmate software sunt numere de înregistrări automate, nu ground truth. Evenimentele automate nu sunt marcaje manuale. Niciun mesaj geometric nu are `levels` de atenție/angajament.

Aceste adaptoare sunt independente, pregătite pentru conectarea ulterioară de către P2/P3. Nu importă codul neintegrat al colegilor și nu modifică EngineCommands/FramePacket. Pentru inferență P1, P2 transmite exclusiv PreparedSequence cu modelul/configurația potrivite. Pentru laborator, P2 trebuie să exporte măsurători per cadru și provenance, nu să prezinte un PredictionResult pe fereastră drept eșantion facial.

Etapa 8: `experimental.FrozenExperiment` fixează profilul C, configurația temporală și de validare, modelul, codul și mediul numai după rulări D cu proveniență compatibilă. `run_video_analysis.py --session-id ... --role ...` exportă un sidecar de proveniență; V necesită `--frozen-plan`. `DashboardSession`/`SessionStore` păstrează opțional rolul D, condițiile manuale și proveniența, cu manifestele vechi compatibile. Referințele manuale sunt separate de automat; condițiile nu reprezintă unghiuri. `validation.evaluate` calculează și clipiri pe scenarii, excluzând evenimentele care traversează limitele; finalul cere un pachet fixat și o proveniență corespunzătoare. Metricile indisponibile rămân `None` (N/A în UI). Comparația C/D/V nu schimbă algoritmul. Protocol, comenzi și limite: `docs/real-world-evaluation.md`.

Etapa 7: `DashboardSession` importă CSV-urile și referințele existente; `evaluate()` deleagă motorului de validare. `VideoNavigator` decodează fără inferență și asociază cadrele prin `frame_index`/`timestamp_ms`; marcajele fără asociere sigură sunt refuzate. `SessionStore` salvează explicit snapshoturi CSV/JSON și permite ștergerea numai a copiilor gestionate, cu validarea domeniului. Dashboardul Qt nu modifică automat predicțiile sau referințele. Detalii în `docs/dashboard-validation.md`.

Etapa 6: `CalibrationManager` reutilizează estimatorii, salvează profile JSON versionate cu referințe minime și injectează estimatorii/pragurile în procesorul video. `validation.evaluate` primește măsurători, configurație și referințe explicite; metricile fără date sau convenții compatibile rămân `None`. Intervalele EAR valide definesc acoperirea evaluării clipirilor. Protocolul și schema de date sunt în `docs/calibration-validation.md`.

Etapa 5: `TemporalAnalyzer.update(VideoMeasurement | TemporalSample) -> TemporalUpdate` furnizează ferestre, geometrie filtrată și evenimente noi, fără inferență. Istoricul și evenimentele sunt limitate temporal și numeric. `VideoProcessor` expune `on_temporal`, `VideoSessionReport.temporal` și exporturi CSV temporale independente. `BlinkEvent` este un eveniment automat nevalidat experimental, separat per ochi. Configurația, disponibilitatea statisticilor și limitele sunt descrise în `docs/temporal-analysis.md`.

Etapa 4: `FaceLandmarker(..., mode="VIDEO").process_video(frame_bgr, timestamp_ms)` păstrează contractul `LandmarkerResult` și cere milisecunde întregi strict crescătoare. Modul IMAGE rămâne implicit. `VideoProcessor.run(source, ...)` produce incremental `VideoMeasurement` prin callback/CSV și returnează `VideoSessionReport`; nu acumulează cadre sau rezultate. Proveniența timestampurilor și disponibilitatea măsurătorilor sunt exportate explicit. Detalii: `docs/video-processing.md`.

Etapa 3: `EyeFeaturesEstimator.estimate(face, (width, height)) -> EyesResult(left, right)` reutilizează `FaceLandmarks`. Rezultatele păstrează EAR, centrul irisului în imagine și poziția în reperul ochiului separat; valorile lipsă sunt `None`. Calibrarea este individuală pentru fiecare ochi. `MediaPipeHeadPose.geometry(bgr) -> FacialGeometry(head_pose, eyes)` utilizează o singură inferență. Contractul geometric și convențiile sunt în `docs/eye-features.md`; nici EAR, nici poziția irisului nu produc clasificări ale atenției.

`AnalysisPipeline` separă detecția, orientarea capului, expresiile și angajamentul. `FrameResult` păstrează timestamp-ul, numărul de fețe, starea feței, `AttentionEstimate`, distribuția expresiei, timpul de inferență și eroarea. `AnalysisResult` agregă numai cadrele disponibile și exportă `summary.json`, `frames.csv`, `windows.csv` și `errors.log`.

YuNet selectează determinist cea mai mare față, fără identificare sau urmărire. Predictorul de expresii este încărcat o dată și primește numai decupajul acelei fețe. MediaPipe este activat doar cu un model `.task` indicat explicit; adaptorul returnează unghiurile din `head_pose.py`, păstrând direcția atenției `unknown`. `HeadPoseEstimator` extrage rotația prin SVD și permite calibrarea neutră prin `R_neutral.T @ R_current`; matricile indisponibile produc unghiuri `None`. Convențiile sunt descrise în `docs/head-pose.md`. `EngagementPredictor` are contractul `predict_clip(frames) -> EngagementResult`, dar predictorul instalat returnează explicit „Model de angajament indisponibil”; expresiile nu sunt convertite în angajament.
# Preview sincronizat pentru UI integrată

Extensia UI reutilizează `FacialFeatureResult`, separat de `PredictionResult`.
Câmpul opțional `overlay: FaceOverlay | None` conține conturul convex aproximativ
al landmarks, punctele ochilor și centrele irisurilor, în coordonate normalizate
ale imaginii. Este permis numai pentru `association_status=matched` și track
disponibil. Nu reprezintă identitate sau direcția exactă a privirii.

`AnalyzedPreview(packet, features, total_frames=None)` validează egalitatea
source_id/run_id/frame_index/capture_epoch/timestamp_ms. P2 construiește perechea
după unica inferență și o păstrează într-un mailbox latest-only per sursă.
`EngineController.take_latest_analysis_preview(source_id)` o consumă. Stop,
restart, eroare și EOF invalidează mailboxul; ultimul rezultat este livrat înainte
de EOF. UI respinge perechile nealiniate și rezultatele altor rulări.

`total_frames` este opțional și provine din metadatele readerului P2, fără altă
captură. Progresul este o estimare din cadre, limitată la 99% până la EOF;
sursele live fără total au progres nedeterminat. `processing_fps` este debitul
de procesare măsurat, nu FPS-ul nominal sau performanța unui clasificator.

Datele geometrice complete sunt exportate de writerul P2 existent. Istoricul P3
recent are bugete: 500 mesaje, 2000 măsurători compacte, 5000 rezultate P1 și
100 identificatori de rulări încheiate per card. Exportul P1 din UI acoperă
istoricul recent, iar exportul geometric copiază fișierele existente după
închiderea workerului. N/A nu este convertit în zero.
# Indice experimental de orientare vizuală

`FacialFeatureResult.visual_orientation` este opțional și conține un
`OrientationResult`, separat de `PredictionResult` / `ModelOutput.levels`.
DTO-ul verifică egalitatea source_id/run_id/frame_index/timestamp_ms/track_id/
capture_epoch cu măsurătoarea geometrică. Contractele predictorului P1 nu se schimbă.

Rezultatul include visual_orientation_score (0–100 sau None), head_alignment și
eye_alignment (0–1 sau None), window_seconds, coverage (fracție temporală 0–1),
valid_seconds, valid_samples, calibration_status, status/reason, parameters,
reference, calibration_generation/calibration_started_ms, algorithm_version și
`validated_for_attention=false`, fix. Nu reprezintă probabilitate de atenție.

Referința folosește măsurătorile deja calculate și este legată de
source/run/epoch/track/reperul capului. În `reference.scope` ordinea este
[source_id, run_id, capture_epoch, track_id, coordinate_frame]. N/A nu este zero.
Calibrarea este explicită și se execută în SourceWorker printr-un Event bounded,
folosind `EngineController.calibrate_visual_orientation(source_id, run_id)`.
Stop/Restart/track/reper nou invalidează referința. UI nu apelează estimatorul.

CSV-ul geometric și importul dashboardului rămân compatibile. Indexul se scrie
în sidecaruri visual_orientation.csv, visual_orientation.jsonl (fiecare cadru)
și visual_orientation.json (rezumat/configurație). JSONL păstrează și generația
calibrării, parametrii și referința folosită la fiecare rezultat, pentru replay.
Detalii de algoritm și limite: [visual-orientation.md](visual-orientation.md).

## Canal offline de engagement pe caracteristici P2

`engine.engagement_features.FeatureWindow` definește separat o fereastră de 10s,
source/run/track/epoch/window ID, schema `p2-engagement-window-v1`, versiunea
preprocesării, 33 de agregate numerice/None, sample_count și status de calitate.
`FeatureEngagementPredictor.predict(FeatureWindow)` returnează nivelul engagement
DAiSEE 0–3 și probabilități/metadate, fără a implementa protocolul video
`Predictor(PreparedSequence)`. `RealPredictor` și contractele comune nu se schimbă.
Intrările incompatibile și insuficiente nu produc nivel/probabilități.
Live/UI sunt dezactivate; nu există fallback. Contract, lifecycle și condițiile
activării: [engagement-predictor-integration.md](ml/engagement-predictor-integration.md).
