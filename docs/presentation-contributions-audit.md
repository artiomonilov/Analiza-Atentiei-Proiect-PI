# Auditul contribuțiilor pentru prezentarea de etapă

Data: 19 noiembrie 2026. Document pentru revizuirea echipei, înainte de PPTX.
Nu reprezintă o declarație de autorat exclusiv și nu bifează checklisturile originale.

## Concluzia verificabilă

Există o aplicație desktop locală cu motor P2, analiză geometrică facială și UI P3.
Artiom are contribuții documentate în fluxul P1 și infrastructura experimentală.
Ilie are extensii documentate ale capturii, detecției, trackingului și motorului P2.
Ema are extensii documentate ale ferestrei principale și formularului P3.
Adaptorul comun, corecțiile de lifecycle și UI geometrică provin din integrare.
Echipa trebuie să confirme contribuția umană efectivă și lucrul asistat de AI.

MVP-ul geometric funcționează tehnic. MVP-ul inițial cu predictor de angajament
antrenat nu este demonstrat: nu există în materialele inspectate un pachet P1
cu ponderi și evaluare reală verificabile. Testele software nu măsoară atenția umană.

## Metodă și nivelul atribuirii

Am confruntat specificația, cele 81 de taskuri P1/P2/P3, rapoartele, codul,
testele, commiturile cu autor și committer, diferențele și snapshoturile locale.
Inspectarea are drept reper sursele Python cu SHA256
`5b0334361e1c005cb799a8e90b28e812518d3988ecbddee15c06b3a525b573a7`.

- **Documentat Git:** autorul/committerul, patchul concret și rolul sunt compatibile.
  Aceasta susține proveniența livrării, nu dovedește cine a tastat fiecare linie.
- **Comun / integrare:** contracte, șablon reutilizat, adaptări și corecții între roluri.
  Un commit înregistrat de Artiom nu transformă automat toată integrarea în aport P1 individual.
- **NECESITĂ CONFIRMARE:** autorat personal, activitate externă, feedback, acces la date
  sau experiment fără dovadă în sursele inspectate. Absența dovezii nu dovedește absența activității.

Statusurile matricei: **I** = software implementat și verificat, **P** = parțial,
**ND** = realizarea cerută nu este demonstrată, **PROPUS** = conținut pregătit acum,
încă neaprobat/neprezentat. „I” nu înseamnă validare pe oameni. NC înseamnă
literal **NECESITĂ CONFIRMARE** pentru atribuirea ori dovada indicată.

## Git actual și rapoarte depășite

| Referință disponibilă | SHA verificat |
|---|---|
| main și origin/main | 4379f098fd0c5e728436dacd22fa835e22b37c0a |
| artiom-branch și origin/artiom-branch | c69808ed7fb71a9972ff1a104f1b6a250301c4cb |
| ilie-p2 și origin/ilie-p2 | 58d8a91a518c06e2585847b3cf2828fde53def5b |
| origin/ema | 3072d653f2557339d41b895a24a679554fcb8c25 |
| integration/artiom-ilie-video și origin/integration/artiom-ilie-video | 63cbf27a5b7ffdcbc371d10c1da27976bba58c36 |
| integration/artiom-ilie-ema-ui, HEAD | c69808ed7fb71a9972ff1a104f1b6a250301c4cb + working tree |

`git ls-remote --heads origin` a confirmat aceste referințe publicate, fără fetch,
merge sau push. Prima încercare în sandbox nu a putut inițializa rezolvarea DNS;
interogarea read-only autorizată în afara sandboxului a reușit. Nu apar actualizări
remote suplimentare față de referințele locale disponibile. UI nu are branch remote publicat.

`63cbf27` este un merge cu părinții c69808e și 58d8a91, autor/committer Git
Artiom Onilov, mesaj „Primul merge”. Include și adaptorul/corecțiile P1–P2.
Afirmația „merge necreat” din rapoartele anterioare este acum istorică.
Acest audit nu a creat commitul și nu rescrie acele rapoarte.

Ema la 86e5a90 este strămoș al Ilie. Origin/ema la 3072d65 nu este strămoș
al Ilie sau al merge-ului 63cbf27. Commiturile Ema suplimentare sunt 1141705
și 3072d65, limitate la MainWindow. UI curentă le adaptează funcțional în working
tree, fără a le avea ca strămoși ai HEAD. Numele local `ema-branch` la 8142576
are autor Git Artiom, nu este dovadă de contribuție Ema. Local `ema` la 86e5a90
este vechi față de origin/ema. Referința de backup este păstrată, fără a o confunda cu versiunea curentă.

În UI există 34 fișiere modificate/noi față de HEAD înaintea auditului, cu
snapshot verificat `artifacts/integration-preservation/artiom-ilie-ema-ui-2026-11-19.zip`,
SHA256 `ec632a207e7b47bc846721e82491ca29b377c2187bbf4a216cbe87d4b08911dd`.
Toate cele 34 de hashuri corespund stării inspectate. Compararea conținutului
cu 63cbf27, normalizând CRLF/LF, identifică 14 fișiere UI/documentație/glue
modificate sau noi. Compararea brută a octeților ar supraestima diferențele.

Copia principală are deja modificări în index, inclusiv un gitlink mode 160000
pentru worktree-ul UI la c69808e. Gitlinkul nu include automat codul UI necomis.
Aceste modificări sunt preexistente și nu au fost atinse. Indexul UI este gol,
MERGE_HEAD lipsește și nu sunt conflicte. Înainte de publicare trebuie revizuită
separat organizarea worktree/gitlink și finalizat istoricul UI.

## Registrul dovezilor de proveniență

| Cod | Dovadă și interpretare |
|---|---|
| G0 | 4379f09, autor/committer Artiom: șablon comun, contracte, EngineController, MainWindow, DemoEngine, ResultHistory, notebookuri. Rol comun și utilizare de template documentate în planning/00 și Task04. Autoratul individual al întregului șablon: NC. |
| G1 | b53e2fd, Artiom: terminal/pipeline/model_stats/vision. Cale istorică de expresii, separată de aplicația integrată. |
| G2 | 6c2e44c, Artiom: face_landmarker; ad83d46: head_pose; 878a9f0: eye_features; fea8d01: video_processor; f4fcfc6: temporal_analysis. Patchurile, nu doar mesajele, stabilesc această ordine. |
| G3 | 51597bc, Artiom: infrastructură ai/data/models/package/predictor/evaluation/cli, calibrare, validare, experimental, dashboard, teste și documentație. c69808e adaugă raportul de planificare Git. |
| G4 | dfea4b2, Ilie: detectare/crop/tracking, captură fișier, secvențe, controller/workers/scheduler și extensii de contract/history. 58d8a91, Ilie: live, reconectare și EngineStats. Nu sunt toate create de la zero. |
| G5 | 86e5a90, Ema: formular, selector imagine, tratarea predicțiilor lipsă. 1141705: elimină filtrul exclusiv demo și adaugă afișarea reală/bannere. 3072d65: selector media video și rafinări de text. Toate modifică MainWindow. |
| G6 | 63cbf27, merge înregistrat de Artiom: conservă sursele și include adaptorul P1–P2, asocierea verificată, ceasul comun, limitele cozilor și protecțiile experimentale. Contribuție de integrare, nu atribuire exclusivă P2 lui Ilie. |
| G7 | Snapshot UI de 34 fișiere + diffuri curente și raportul UI: desktop.py, source_card.py, extindere MainWindow, overlay sincronizat, export/dashboard, teste UI. Integrare comună asistată de agent, autorat personal NC. |

Nu folosim numărul de commituri/linii ca procent de muncă sau evaluare individuală.
Emailurile autorilor nu sunt necesare în prezentare și nu sunt reproduse aici.

## Registrul fișierelor și testelor pentru matrice

| Cod | Fișiere / dovezi verificabile |
|---|---|
| DATA | `src/audience_analysis/ai/data.py`, `dataset.py`, `notebooks/00_dataset_audit.ipynb`, `configs/manifest.example.csv` |
| MODEL | `ai/models.py`, `ai/package.py`, `ai/predictor.py`, `ai/evaluation.py`, `ai/cli.py`, `models.py`, `experiment.py` |
| CONTRACT | `contracts.py`, `config.py`, `docs/contracts.md`, `video/preprocessing.py` |
| GEO | `face_landmarker.py`, `head_pose.py`, `eye_features.py`, `vision.py`, `geometric_api.py` |
| TIME | `temporal_analysis.py`, `video_processor.py`, `compare_blinks.py` |
| EXP | `calibration.py`, `validation.py`, `experimental.py`, `dashboard_data.py`, `ui/experimental_dashboard.py`, `calibrate_session.py`, `run_validation.py`, `experimental_session.py` |
| INPUT | `video/sources.py`, `video/preprocessing.py`, `video/tracking.py`, `video/sequences.py` |
| ENGINE | `engine/controller.py`, `engine/workers.py`, `engine/scheduler.py`, `engine/stats.py` |
| ADAPT | `engine/facial.py`, `facial_features.py`, `facial_export.py`, `engine/cli.py` |
| UI | `ui/main_window.py`, `ui/source_card.py`, `ui/history.py`, `ui/demo_engine.py`, `desktop.py`, `__main__.py`, `start-desktop.ps1` |
| NOTES | cele cinci documente `docs/presentation-*.md`, rapoartele etapelor și planning/ |

Căile fără prefix sunt relative la `src/audience_analysis/`, exceptând scripturile
din rădăcină, notebookurile, configs și docs menționate explicit.

| Teste | Set / exemple importante |
|---|---|
| TA | `tests/ai/test_p1_completion.py`, `test_predictors.py`: splituri, lipsă labels, paritate, manifest/hash, ModelUnavailable, refuz export fără dovezi, comparație pe subset comun |
| TG | `tests/terminal/test_face_landmarker.py`, `test_head_pose.py`, `test_eye_features.py`, `test_geometric_api.py`: matrici și landmarks sintetice, lipsuri, calibrare |
| TT | `tests/terminal/test_temporal_analysis.py`, `test_video_processor.py`: praguri individuale, gapuri, ferestre, blink export și cleanup |
| TX | `tests/terminal/test_calibration.py`, `test_validation.py`, `test_experimental.py`, `test_dashboard.py`: referințe, roluri, proveniență, freeze/V, CSV/adnotare Qt |
| TP | `tests/video/test_preparation.py`, `tests/engine/test_scheduler.py`, `test_controller.py`: preprocesare și lifecycle |
| TI | `tests/engine/test_facial_integration.py`: `test_p2_one_capture_one_model_per_frame_export_and_dashboard`, paritate cu procesorul original, reset/ținte, timp, limite, C/D/V, release și două surse |
| TU | `tests/ui/test_real_integration.py` (18 cazuri), `test_window.py`, `test_entrypoints.py`: formular, REAL/DEMO, N/A, patru surse mock, preview, Stop/Restart, EOF, export și dashboard |
| TL | `tests/test_core.py`, `test_runtime.py`, alte teste istorice incluse în selecția auditului. Training/checkpoint sunt deselectate explicit |

Prezența unui test nu este atribuită automat autorului modulului. Testele comune
TI/TU și completările TA apar în integrare/fluxul Artiom, nu ca probe că Ilie/Ema
le-au scris individual. Autoratul și contribuția la review/testare: NC unde nu există dovadă distinctă.

## Artiom / P1: inventarul funcțional

| Componentă și scop | Comportament real / fișiere | Task | Dovadă / teste | Stare și limită |
|---|---|---|---|---|
| Data Layer | Manifest, labels lipsă distincte de zero, disjuncție participanți/clipuri/conținut, cache PreparedSequence: DATA | P1-S2.1/2.2 | G3, TA | Software I, corpus DAiSEE efectiv și licență ND |
| Model Layer | Fabrici mean/GRU reutilizează MobileNetV3 Small din models.py, fără download implicit | P1-S2.4/S5.1 | G0/G3, TA | Arhitecturi I, antrenare/comparație reală ND |
| RealPredictor | Load-once al pachetului, logits finite și classes 0–3, is_demo=False, eroare explicită | P1-S3.3 | G3, TA | Adaptor I, ponderi reale de angajament ND |
| Packaging/evaluare | Manifest, hash, tensor-only load, export strict, R0 train-only, macro-F1/BA/confuzie pe date oferite | P1-S3.2/3.4/S6.3 | G3, TA | Infrastructură I, declarația trained din manifest nu dovedește calitatea |
| MediaPipe / landmarks | Încarcă .task local, instanță IMAGE/VIDEO reutilizată, landmarks/blendshapes/matrice 4×4 | Etapa E1, extensie P1 | G2, TG | Adaptor I, model Google reutilizat, nu antrenat de echipă |
| Head Pose | Separă rotația prin SVD, grade Euler și calibrare neutră | E2 | G2, TG | I geometric, fără MAE real în lipsa unei referințe independente |
| EAR / iris | EAR pe ochi în pixeli, iris în reper local normalizat și referință neutră | E3 | G2, TG | I geometric, fără punct exact pe ecran sau detectarea tuturor ocluziilor |
| Video geometric | Procesorul original și măsurători per cadru, FrameClock, export incremental | E4 | G2, TT | I, calea --ui folosește captura P2, nu îl rulează în paralel |
| Temporal | Ferestre, histerezis EAR calibrat, blink events, variație circulară, lipsuri | E5 | G2/G3, TT | I, fără prag universal sau interpretare cognitivă |
| Calibrare / validare | Profil individual, metrici numai cu referințe compatibile, timestamp pairing | E6 | G3, TX | Infrastructură I, evaluare umană independentă ND |
| Dashboard experimental | QtCharts, CSV, adnotare manuală, sesiuni și rapoarte | E7 | G3, TX | Flux P1 experimental, nu MainWindow Ema |
| C01/D01/V01 | Separare, freeze, hashuri/receipts, scenarii și comparație | E8 | G3/G6, TX/TI | Software I, pilot real autorizat ND |
| Adaptor comun | FacialAnalysisSession, DTO separat, asociere YuNet/MP, sincronizare/export/UI | Integrare P1–P2–P3 | G6/G7, TI/TU | I în integrarea comună, atribuirea personală NC |

E1–E8 sunt cererile de extensie geometrică/experimentală, nu taskuri originale
P1-S*. Nu prezentăm faptul că aceste extensii funcționează drept închiderea
taskurilor DAiSEE, antrenare și evaluare a angajamentului.

Există local `models/face_landmarker.task`, YuNet ONNX în assets și, în proiectul
părinte, cache HF `jihedjabnoun/vit-face-emotion-recognition` la revizia
ec667156e4f9a2e329911a1da5c13572ae3d75d4. Configul HF are șapte expresii,
nu patru niveluri de angajament. Este o cale terminal istorică separată.
Nu spunem „nu există niciun model” și nu folosim acel cache drept weights P1.
Notebookurile de audit/baseline/GRU/export inspectate au zero celule executate
și zero outputs salvate. Rulările Colab nesalvate: NECESITĂ CONFIRMARE.

## Ilie / P2: baza individuală și schimbările comune

| Componentă | Dovadă în livrările Ilie | Ce adaugă integrarea G6/G7 |
|---|---|---|
| Video fișier | FileSource, metadata și read/close în dfea4b2, extins în 58d8a91 | FrameClock comun cu POS_MSEC/fallback, strict ms și export contextual |
| Cameră/rețea | LiveSource, buffer latest, reconectare și redacția adreselor în 58d8a91 | Lease unic, release pe owner, timeout și protecții la restart; dispozitive reale încă ND |
| YuNet/crop | FaceDetector și selectarea cropurilor în dfea4b2 | Folosirea datelor pentru asocierea explicită MP, max. opt fețe vizibile |
| Tracking | FaceTracker IoU și track_id în dfea4b2 | Expirare înainte de matching, buget 32 și reseturi fără transfer de calibrare |
| Secvențe/preprocesare | Extinde SequenceBuilder/prepare_bgr și rularea per track | Istoric dimensionat temporal, decimare și buget verificat, fără copie în UI |
| Controller/workers | Extinde șablonul comun, păstrează AI worker unic P1 | geometry_factory, notificări comasate, run_finished și preview sincronizat |
| Scheduler | Extensii per track și verificarea cererilor în dfea4b2/58d8a91 | Pending implicit 1/sursă, global 16, confirmare de livrare și chei de run corecte |
| Start/Stop/EOF | Comenzi și răspunsuri în branchul Ilie | Așteaptă eliberarea capturii vechi la restart, respinge late results, flush înainte de EOF |
| Statistici | EngineStats în 58d8a91 | Izolare după run și bugete pentru istorice |
| Legătură AI/P3 | Contracte, preview și result_ready moștenite/extinse | Adaptorul MediaPipe, AnalyzedPreview, DTO facial și afișarea P3 sunt integrare comună |

Ilie nu primește automat credit pentru toate fișierele moștenite prin merge,
pentru adaptorul facial sau pentru corecțiile R03–R07. G4 dovedește patchurile
P2 proprii, iar G6/G7 delimitează îmbunătățirile comune. Teste: TP/TI/TU.

## Ema / P3: baza individuală și schimbările comune

| Componentă | Dovadă Ema / bază existentă | Adaptare comună actuală |
|---|---|---|
| Fereastra principală | Scheletul este G0; Ema îi extinde organizarea și titlul în G5 | Layout păstrat ca formular/controale/preview/istoric, extins prin SourceCard |
| Formular și alegere media | 86e5a90 adaugă câmpurile; 3072d65 include video | R01: SourceConfig numit, tip explicit, validare și erori inline |
| Start/Stop | Comenzi în șablon, adaptate de Ema la formular | Motor real injectat și restart izolat per sursă |
| REAL/DEMO și rezultate | 1141705 acceptă deja is_demo=False și etichetează rezultatele | R02: mod explicit, respinge marcaje incompatibile, N/A și status P1 separat |
| Preview | QImage BGR/ratio există din G0; Ema adaugă verificări de lipsă/formă | Pereche același source/run/frame/epoch/time, overlay din asocierea verificată |
| Head/eye/temporal | Nu sunt afișate în origin/ema | SourceCard și AnalyzedPreview din G7 |
| Istoric/export P1 | ResultHistory/export CSV sunt G0, cu extensie track în G4 | Buget, detalii, export geometric și rezultate anterioare pe disc |
| Multi-sursă | Nu există operare completă cu 4 surse în origin/ema | Patru taburi, profil per sursă și validare max. 4 în G7 |
| Dashboard | ExperimentalDashboard este G3, flux P1 | G7 adaugă butonul pentru instanța existentă, fără dashboard nou |
| Semnale și închidere | G0/G5 folosesc motor injectat și Signal/Slot | G7 conectează geometry/model/run signals și curăță obiectele Qt înainte de exit |

Nicio probă Git inspectată nu arată că Ema a scris individual testele TU,
source_card.py, adaptorul facial sau dashboardul experimental. Aceste atribuiri
sunt NECESITĂ CONFIRMARE. Ema poate prezenta modulul P3 ca responsabil,
cu formularea explicită a contribuțiilor comune.

## Matricea completă a taskurilor

Legendă branch: **A** = artiom-branch, **P** = origin/ilie-p2, **E** = origin/ema,
**I2** = integrarea P1–P2 la 63cbf27, **I3** = UI working tree verificat.
Codurile de fișiere/teste sunt definite mai sus și constituie dovezile fiecărui rând.
Taskurile rămân nebifate în checklisturile sursă până la validarea echipei.

### P1: 27 de taskuri

| Feature | Task ID | Responsabil planificat | Contribuție verificată | Branch | Fișiere | Teste | Status |
|---|---|---|---|---|---|---|---|
| Acces și condiții DAiSEE | P1-S1.1 | Artiom / P1 | Acces/licență și fișiere efective: NC | A | DATA | TA | ND |
| Documentare date și metode | P1-S1.2 | Artiom / P1 | Notițe și surse G3, lectură individuală NC | A | NOTES/DATA | — | P |
| Dimensiuni și niveluri | P1-S1.3 | Artiom / P1 | Schema 4×4 G3, etichete reale neinspectate | A | DATA/MODEL | TA | P |
| Colab și exemplu P1 | P1-S1.4 | Artiom / P1 | Exemplu software G0, execuție Colab NC | A | MODEL/notebooks | TA | P |
| Manifest și loader | P1-S2.1 | Artiom / P1 | Cod G3, corpus efectiv ND | A | DATA | TA | P |
| Separarea datelor | P1-S2.2 | Artiom / P1 | Guard software G3, split DAiSEE real NC | A | DATA | TA | P |
| Intrare comună P1/P2 | P1-S2.3 | Artiom / P1 | prepare_bgr reutilizat, paritate sintetică G3/G6 | A/P/I2 | CONTRACT/DATA | TA/TP | P |
| Loader și mean/R0 | P1-S2.4 | Artiom / P1 | Fabrici și reper train-only G3, fără antrenare | A | MODEL | TA | I software |
| Antrenare baseline | P1-S3.1 | Artiom / P1 | Nu există weights/evaluare autorizate demonstrate | A | MODEL/notebooks | training exclus | ND |
| Evaluare baseline vs R0 | P1-S3.2 | Artiom / P1 | Metrici implementate G3, rezultate reale ND | A | MODEL | TA | P |
| Predictor local | P1-S3.3 | Artiom / P1 | Adaptor strict G3, eroare explicită dacă lipsește modelul | A | MODEL | TA | I adaptor |
| Colab/local și pachet real | P1-S3.4 | Artiom / P1 | Traseu software G6/G7, paritate/model real ND | A/I2/I3 | MODEL/ADAPT/UI | TA/TI/TU | P |
| Conținut prezentare AI | P1-S4.1 | Artiom / P1 | Note P1 existente și propunere comună în acest audit | A/I3 | NOTES | revizuire documente | PROPUS |
| Exemple corecte/greșite autorizate | P1-S4.2 | Artiom / P1 | Nicio evaluare pe clipuri umane etichetate demonstrată | A | MODEL/EXP | — | ND |
| Fixarea modelului pentru demo | P1-S4.3 | Artiom / P1 | Cod identificat prin hash, model angajament ND | A/I3 | MODEL/NOTES | TA/TU | P |
| Feedback AI al profesorului | P1-S4.4 | Artiom / P1 | Nu există consemnare verificată, NC | A | NOTES | — | ND |
| GRU implementat și antrenat | P1-S5.1 | Artiom / P1 | Arhitectură G0/G3 și forward, antrenare ND | A | MODEL | TA | P |
| Comparație mean/GRU | P1-S5.2 | Artiom / P1 | Comparator G3, rezultate comune reale ND | A | MODEL | TA | P |
| Ieșiri suplimentare | P1-S5.3 | Artiom / P1 | Capete configurabile G3, fiecare antrenare/evaluare ND | A | MODEL | TA | P |
| Predare predictor extins | P1-S5.4 | Artiom / P1 | Format și indisponibilitate G3, pachet real ND | A/I2/I3 | MODEL/CONTRACT | TA/TI/TU | P |
| Evaluare finală pe test | P1-S6.1 | Artiom / P1 | Guards de split/freeze, rezultate finale reale ND | A | MODEL/EXP | TA/TX | P |
| Experiment rezoluție/crop | P1-S6.2 | Artiom / P1 | Configurații există, experiment cu etichete ND | A/P | CONTRACT | TA/TP | ND experiment |
| Export și rulare locală | P1-S6.3 | Artiom / P1 | Pachet software și normalizare G3, weights reale ND | A/I3 | MODEL/NOTES | TA/TU | P |
| Articol și poster AI | P1-S6.4 | Artiom / P1 | Documente tehnice/drafturi G3, livrabile finale NC | A/I3 | NOTES | — | P |
| Pachet AI final | P1-S7.1 | Artiom / P1 | Cod și notebookuri, weights/dataset/evaluare ND | A | MODEL/DATA | TA | P |
| Repetiție și rezervă | P1-S7.2 | Artiom / P1 | Comenzi/capturi tehnice, repetiție comună NC | A/I3 | NOTES | TU | P |
| Prezentare personală | P1-S7.3 | Artiom / P1 | Text oral propus, prezentare efectivă NC | I3 | NOTES | — | PROPUS |

### P2: 27 de taskuri

| Feature | Task ID | Responsabil planificat | Contribuție verificată | Branch | Fișiere | Teste | Status |
|---|---|---|---|---|---|---|---|
| Captură video locală | P2-S1.1 | Ilie / P2 | FileSource G4 și captură sintetică G6 | P/I2 | INPUT | TP/TI | I |
| Detecție și limite | P2-S1.2 | Ilie / P2 | YuNet G4, limite documentate, studiu individual NC | P | INPUT | TP | I software |
| Schița motorului | P2-S1.3 | Ilie / P2 | G0/G4 și arhitectura exactă actuală | A/P/I3 | ENGINE/NOTES | TI | I documentație |
| Acordul de responsabilități | P2-S1.4 | Ilie / P2 | Contract scris G0, acord efectiv al echipei NC | A/P | CONTRACT/NOTES | — | P |
| Contracte comune | P2-S2.1 | Ilie / P2 | G0/G4, extensii G6/G7, atribuție comună | A/P/I2/I3 | CONTRACT/ADAPT | TP/TI/TU | I |
| Citire în fundal și istoric | P2-S2.2 | Ilie / P2 | G0/G4, limite consolidate G6 | P/I2 | INPUT/ENGINE | TP/TI | I |
| Preprocesare și selectare temporală | P2-S2.3 | Ilie / P2 | G0/G4/G6, fără copie P1/UI | A/P/I2 | CONTRACT/INPUT | TA/TP/TI | I software |
| Coada cu surse simulate | P2-S2.4 | Ilie / P2 | G0/G4 și protecții bounded G6 | P/I2 | ENGINE | TP/TI | I |
| Traseu video real/AI | P2-S3.1 | Ilie / P2 | Captură/crop G4, geometrie G6, model angajament ND | P/I2 | INPUT/ADAPT | TI | P MVP inițial |
| Un pending și un worker P1 | P2-S3.2 | Ilie / P2 | Bază G0/G4, garanții globale G6 | P/I2 | ENGINE | TP/TI | I |
| Asociere cerere/răspuns | P2-S3.3 | Ilie / P2 | G4 plus chei/run/ack și canale separate G6/G7 | P/I2/I3 | ENGINE/CONTRACT | TP/TI/TU | I |
| Start/Stop/Restart | P2-S3.4 | Ilie / P2 | G4, izolare și eliberare înainte de restart G6 | P/I2 | ENGINE/INPUT | TI/TU | I |
| Cazuri de demo | P2-S4.1 | Ilie / P2 | Sintetic valid/no-face/EOF/insuficient, oameni ND | P/I2/I3 | INPUT/ENGINE | TI/TU | P |
| Explicația motorului | P2-S4.2 | Ilie / P2 | Documentație G4/G6 și notele propuse acum | P/I3 | NOTES/ENGINE | — | PROPUS |
| Timpi și statistici | P2-S4.3 | Ilie / P2 | EngineStats G4, separare media/procesare G6 | P/I2 | ENGINE | TP/TI | I software |
| Feedback și corecții | P2-S4.4 | Ilie / P2 | Corecții G6, feedback efectiv NC | P/I2 | ENGINE/NOTES | TI | P |
| Cameră și flux de rețea verificat | P2-S5.1 | Ilie / P2 | Cod live/reconnect G4, hardware real ND | P/I2 | INPUT | TI mocks | P |
| Izolare și alternare surse | P2-S5.2 | Ilie / P2 | G4/G6, două surse motor și patru UI mock | P/I2/I3 | ENGINE | TI/TU | I software |
| Înlocuire/contori/preview latest | P2-S5.3 | Ilie / P2 | G4/G6, fără acumulare nelimitată de rezultate | P/I2 | ENGINE | TP/TI | I |
| Deconectare și eliminare | P2-S5.4 | Ilie / P2 | G4/G6, teste ownership/mock, rețea reală ND | P/I2 | INPUT/ENGINE | TI | P |
| Suprasolicitare software | P2-S6.1 | Ilie / P2 | Limite și predictor lent, întăriri G6 | P/I2 | ENGINE | TP/TI | I teste sintetice |
| Oprire/reset/late replies | P2-S6.2 | Ilie / P2 | Corecții G6 și integrare Qt G7 | P/I2/I3 | ENGINE/UI | TI/TU | I |
| Experiment de preprocesare | P2-S6.3 | Ilie / P2 | Paritate numerică, comparație pe date reale ND | A/P | INPUT/CONTRACT | TA/TP | P |
| 10 minute și memorie pe laptop | P2-S6.4 | Ilie / P2 | Smoke scurt există, rulare 10 min măsurată ND | P/I3 | ENGINE/NOTES | TI/TU | ND cerință durată |
| Sursele prezentării și rezervă | P2-S7.1 | Ilie / P2 | Clip tehnic local, cameră/rețea autorizate NC | P/I3 | INPUT/NOTES | dovezi native | P |
| Documentarea comenzilor | P2-S7.2 | Ilie / P2 | README motor G4/G6 și anexă actuală | P/I2/I3 | ENGINE/NOTES | TI | I documentație |
| Prezentare motor și stop | P2-S7.3 | Ilie / P2 | Scenariu propus, prezentare efectivă NC | I3 | NOTES | — | PROPUS |

### P3: 27 de taskuri

| Feature | Task ID | Responsabil planificat | Contribuție verificată | Branch | Fișiere | Teste | Status |
|---|---|---|---|---|---|---|---|
| GitHub, acces și reguli | P3-S1.1 | Ema / P3 | Repo/reguli G0, organizarea nominală NC | A/E | NOTES | Git inspectat | P |
| Mediu și fereastră Qt | P3-S1.2 | Ema / P3 | Șablon G0 și utilizare G5, mediu individual NC | A/E | UI/NOTES | TU | I software |
| Schița ecranului | P3-S1.3 | Ema / P3 | Șablon G0, extindere formular G5 | A/E | UI | TU | I |
| Comenzi agreate cu P2 | P3-S1.4 | Ema / P3 | API G0/G4, întâlnirea/acordul personal NC | A/P/E | CONTRACT/UI | TU | P |
| Formular și card valid | P3-S2.1 | Ema / P3 | G5 formular, R01 completat în G7 | E/I3 | UI/CONTRACT | TU | I actual |
| DemoEngine | P3-S2.2 | Ema / P3 | G0, moștenit de P3, autorat personal NC | A/E | UI | TU | I comun |
| Preview, interval și stări | P3-S2.3 | Ema / P3 | G0/G5, marcare explicită G7 | E/I3 | UI | TU | I |
| Signal/Slot în threadul UI | P3-S2.4 | Ema / P3 | Bază G0/G5, semnale geometrice G7 | E/I3 | UI/ENGINE | TU | I |
| Selector video și motor real | P3-S3.1 | Ema / P3 | Selector G5, composition root real G7 | E/I3 | UI/ADAPT | TU | I actual |
| Cadru/casetă și predicție separată | P3-S3.2 | Ema / P3 | G7 afișează contur convex matched, nu casetă YuNet explicită | I3 | UI/ADAPT | TU | P față de textul taskului |
| Indisponibilitate/EOF | P3-S3.3 | Ema / P3 | G5 N/A și rezultate reale, izolare mod/run G7 | E/I3 | UI | TU | I |
| Testare comună și MVP | P3-S3.4 | Ema / P3 | Teste G7, smoke Windows, model angajament ND | I3 | UI/NOTES | TU | P MVP inițial |
| Prezentare 6–7 slide-uri | P3-S4.1 | Ema / P3 | Șapte slide-uri propuse acum, fără PPTX sau aprobare | I3 | NOTES | verificare documente | PROPUS |
| Demo cu model real de evaluare | P3-S4.2 | Ema / P3 | MediaPipe real tehnic, predictor angajament ND | I3 | UI/NOTES | TU/native | P |
| Laptop și pornire | P3-S4.3 | Ema / P3 | Launcher G7, fereastră Windows demonstrată | I3 | UI/NOTES | TU/native | P repetiție finală |
| Feedback și corecții repartizate | P3-S4.4 | Ema / P3 | Feedback profesor/acceptare nominală NC | E/I3 | NOTES | — | ND |
| Grilă 3–4 surse | P3-S5.1 | Ema / P3 | G7 are 4 taburi și operare separată, nu grilă simultană | I3 | UI | TU mocks | P față de grilă/hardware |
| Dimensiuni disponibile și vechime | P3-S5.2 | Ema / P3 | G5/G7 afișează numai levels oferite, nu model extins validat | E/I3 | UI/CONTRACT | TU | P model real |
| Istoric acceptat/deduplicat | P3-S5.3 | Ema / P3 | G0/G4, bugete și detalii G7 | A/P/I3 | UI | TU | I recent |
| CSV și lipsuri | P3-S5.4 | Ema / P3 | CSV G0/G4, export geometric și buget G7 | I3 | UI/ADAPT | TU/TI | I |
| UI și close în procesare | P3-S6.1 | Ema / P3 | G7, respingere late replies și cleanup Qt | I3 | UI/ENGINE | TU | I software |
| Verificare exporturi | P3-S6.2 | Ema / P3 | G7, celule goale, moduri și copie CSV identică | I3 | UI/ADAPT | TU | I |
| Instalare curată și README | P3-S6.3 | Ema / P3 | Wheel în target separat G7, instalare OS curată ND | I3 | UI/NOTES | TU/build anterior | P |
| Articol/poster/demo rezervă | P3-S6.4 | Ema / P3 | Materiale de pregătire există, livrabile finale NC | I3 | NOTES | — | P |
| Pachet final comun | P3-S7.1 | Ema / P3 | Cod local prezent, model/articol/poster finale ND | I3 | NOTES | — | P |
| Demonstrație și explicații | P3-S7.2 | Ema / P3 | Demo tehnic documentat, prezentarea efectivă NC | I3 | UI/NOTES | native anterior | PROPUS |
| Contribuția personală | P3-S7.3 | Ema / P3 | Audit și note propuse, confirmare Ema/echipă NC | I3 | NOTES | — | PROPUS |

## Separarea contribuțiilor și restanțe

**Individuale documentate:** extensiile P1 din G1–G3, P2 din G4 și MainWindow
din G5. **Comune:** G0, contractele și integrarea G6/G7. **NC:** autoratul uman
al schimbărilor comune, munca externă, drepturile datasetului și contribuția efectivă
la teste/review. Nu atribuim toate widgeturile Emei sau toate threadurile lui Ilie.

Nu sunt demonstrate: antrenarea DAiSEE, mean vs GRU evaluat, cele patru ieșiri
antrenate, paritatea Colab/model real, scenarii umane C/D/V independente,
camera/rețeaua pe hardware țintă, 10 minute de stabilitate cu măsurători,
posterul/articolul final, feedbackul profesorului și repetiția comună.

F8/F9 din specificația veche menționează atenție/oboseală și voting. Nu există
un asemenea clasificator validat în aplicația integrată. Cererile ulterioare
au limitat explicit etapa la geometrie și evaluare. Obiectivele viitoare și
corespondența lor cu evaluarea academică trebuie confirmate de echipă.

## Ce trebuie confirmat înainte de PPTX

1. Fiecare membru validează rândurile sale și distinge implementare, reutilizare,
   colaborare și asistență AI. Confirmarea nu se deduce din contul Git.
2. Echipa confirmă cine a realizat efectiv adaptorul, corecțiile P2, UI comună,
   testele și review-ul. Până atunci rămân comune / NECESITĂ CONFIRMARE.
3. Confirmați eventualele experimente Colab, modelul angajament și licențele
   care nu apar în materiale, cu artefacte verificabile înainte de afirmații în PPT.
4. Confirmați drepturile capturilor și clipului pentru demonstrație. Capturile
   propuse acum sunt tehnice fără persoane, nu probe de acuratețe umană.
5. Confirmați numele complete, cadrul academic, durata prezentării, ordinea
   vorbitorilor și versiunea exactă de cod înainte de repetiție.
6. Revizuiți istoricul UI/gitlink și diagnosticul Windows/OpenCV, fără a modifica
   retrospectiv dovezile testelor. Acest audit nu execută integrare Git.

Rezultatele rerulării curente, arhitectura exactă, comenzile și diagnosticele
sunt în [anexa tehnică](presentation-technical-appendix.md). Cele 7 slide-uri
sunt în [structură](presentation-stage-outline.md), iar textul oral este în
[note](presentation-speaker-notes.md). [Inventarul vizual](presentation-assets.md)
separă capturile reale ale programului de datele sintetice și materialele lipsă.
