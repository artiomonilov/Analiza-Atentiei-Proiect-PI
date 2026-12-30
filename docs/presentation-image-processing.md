# Materiale pentru prezentarea academică de prelucrare a imaginilor

13 decembrie 2026. Bază: `124d906d30c714dc834bb7393ca0a033372da8ca`,
branch `codex/video-engagement-ml`. Cele două commituri Stage14 rămân intacte.
Acesta este pachetul de conținut și dovezi pentru PowerPoint. Acceptarea manuală
per operație așteaptă rezultatele utilizatorului, conform
[demo-readiness.md](demo-readiness.md). Titlul „versiune stabilă acceptată”
nu este încă justificat de mesajul care anunță doar finalizarea verificării.

## 1. Obiectivul prezentării

Explicăm cum transformă aplicația cadrele video în caracteristici faciale,
cum le păstrează asociate temporal și cum le afișează/exportă. Tema principală
este procesarea imaginilor: captură, culoare, redimensionare, detecție,
landmarks, geometrie și agregare temporală.

Formulare de deschidere propusă:

> Aplicația procesează local un videoclip autorizat. Detectăm fețele,
> estimăm reperele faciale și calculăm orientarea capului, deschiderea ochilor
> și poziția irisurilor. Urmărim aceste caracteristici în timp și păstrăm
> explicit cadrele în care informația este indisponibilă.

Rezultatele descriu ieșirile algoritmilor. Evaluarea atenției cognitive ar
necesita alte etichete și validări. Modelul de engagement rămâne dezactivat.

## 2. Scenariu demo de patru minute

**Scenariu propus, încă necronometat în repetiția manuală raportată.**
Timpii sunt ținte de prezentare, nu măsurători ale vitezei aplicației.
Comanda exactă de lansare este în [raportul de readiness](demo-readiness.md#mediul-și-comanda-exactă).
Pregătiți din timp modelul `.task`, clipul autorizat, controlul fără persoane
și un director nou de export. Verificați dreptul de afișare al materialului.

| Interval | Acțiune | Explicația vorbitorului / dovada de arătat |
|---|---|---|
| 0:00–0:25 | Lansați `start-desktop.ps1` | MOD REAL, surse explicite și engagement MODEL_UNAVAILABLE |
| 0:25–1:10 | Selectați S01 și porniți videoclipul | O captură P2, preview, contur și repere ale ochilor pe același cadru |
| 1:10–1:45 | Arătați caracteristicile și contextul | Yaw/pitch/roll în grade, EAR fără unitate, iris local, frame/time/track. Dacă clipul a ajuns la EOF, precizați că afișați ultimul cadru |
| 1:45–2:30 | Restart, Stop activ, apoi run nou până la EOF | Run_id distinct, export parțial după Stop, export închis după EOF. Apăsați Stop înainte de terminarea sursei |
| 2:30–3:20 | Deschideți CSV-ul și dashboardul | Datele provin din rularea selectată. Indicați graficele și golurile, fără interpolarea cadrelor invalide |
| 3:20–3:45 | Rulați controlul tehnic fără persoane | NO_FACE și N/A. Declarați explicit caracterul sintetic al controlului |
| 3:45–4:00 | Închideți aplicația și delimitați rezultatul | Lifecycle cooperativ, exporturi păstrate, funcții geometrice și cercetare ML separate |

Repetiția trebuie să confirme că materialul permite Stop activ în intervalul
ales. Dacă un clip scurt se termină înainte de click, repetați pe materialul
pregătit pentru lifecycle. Nu numiți acel click o oprire în timpul procesării.
Nu introduceți webcamuri, rețea sau patru surse într-un demo scurt dacă nu au
fost confirmate în aceeași configurație. Păstrați încă un minut pentru întrebări,
fără a depăși cinci minute pentru demonstrația principală.

## 3. Structură de conținut pentru PowerPoint

Propunere: **12 slide-uri principale, inclusiv coperta**, cu demo-ul de mai sus
separat. Numele complete, instituția și cerințele cursului se adaugă numai din
date confirmate. Textul următor este material pentru slide-uri și note, nu
o declarație că există deja un deck PowerPoint finalizat.

### Slide 1. Caracteristici faciale din secvențe video

Text: „Aplicație locală integrată P1/P2/P3”. Subtitlu: „Captură, detecție,
geometrie facială și analiză temporală”.

Vizual: schema simplificată a fluxului sau UI de pornire cu proveniență.
Nu folosiți o captură sintetică drept fotografie a unei măsurători umane.
Note: introduceți întrebarea tehnică, ce calculăm din pixeli și ce păstrăm
atunci când o măsurătoare nu este disponibilă.

### Slide 2. P1, P2 și P3 împart responsabilitățile

Text: P2 deține captura, preprocesarea și lifecycle-ul. P1 furnizează analiza
facială. P3 afișează rezultatele primite prin motorul injectat.

Vizual: `image-processing-demo.mmd`, păstrând ramurile YuNet și MediaPipe.
Note: un singur frame intră în ambele analize, iar rezultatul geometric se
întoarce cu aceleași identificatoare. Integrarea și contractele sunt comune.
Surse: `desktop.py`, `engine/controller.py`, `engine/facial.py`, `ui/main_window.py`.

### Slide 3. Captura video păstrează cadrul și timpul

Text: FileSource citește cadrul BGR. FrameClock atribuie timestampul media.
P2 atașează source_id, run_id și frame_id.

Vizual: diagramă cu un cadru și câmpurile de context, ca obiecte editabile.
Note: timpul media și timpul de procesare au roluri diferite. La restart,
un run_id nou previne afișarea rezultatelor vechi în noua rulare.
Surse: `video/sources.py`, `video_processor.py`, `contracts.py`.

### Slide 4. Fiecare analiză primește formatul de imagine potrivit

Text: YuNet primește o imagine redimensionată proporțional și completată
într-un canvas de 320×320. MediaPipe primește o copie RGB contiguă a cadrului
complet. Casetele YuNet sunt readuse în coordonatele imaginii originale.

Vizual: două ramuri explicite, cu rezoluțiile și convențiile de culoare.
Note: în codul actual, MediaPipe nu primește automat cropul YuNet. Cropurile
și tensorii pentru predictorul opțional de engagement formează altă ramură.
Normalizarea ImageNet a experimentelor ROI offline nu se aplică încă o dată
intrării MediaPipe. Surse: `video/preprocessing.py`, `face_landmarker.py`.

### Slide 5. YuNet localizează fețele, iar trackingul le asociază între cadre

Text: FaceDetectorYN produce detecții. P2 filtrează dimensiunea minimă,
construiește cropuri și urmărește casetele prin IoU.

Vizual: casetă facială dintr-o captură cu proveniență, dacă este disponibilă,
sau diagramă geometrică etichetată „schemă”.
Note: în configurația locală, pragul score este 0,8, fața minimă 40 px și
marginul cropului 0,15. Sunt parametri de implementare, fără garanție de
performanță pe orice cameră. Un track local nu identifică biometric persoana.
Surse: `video/preprocessing.py`, `video/tracking.py` și
[referința OpenCV](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html).

### Slide 6. MediaPipe estimează reperele faciale în mod VIDEO

Text: Face Landmarker furnizează landmarks, blendshapes și matrice facială.
Wrapperul actual configurează o singură față și timpi strict crescători.

Vizual: overlay real de landmarks, numai după identificarea capturii manuale.
Până atunci se folosește diagrama, fără a fabrica un overlay demonstrativ.
Note: documentația oficială descrie 478 de landmarks pentru modelul Face
Landmarker. În aplicație, aceleași rezultate alimentează capul și ochii.
Blendshapes nu devin automat etichete de atenție.
Surse: `face_landmarker.py`, `engine/facial.py` și
[documentația MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python).

### Slide 7. Head Pose separă rotația de scalare

Text editabil: `T = [A t; 0 1]`, `A = UΣVᵀ`, `R = UVᵀ`.
Rezultate: yaw, pitch și roll în grade.

Vizual: axele și o rotație schematică, clar etichetată, plus valori reale
numai din cadrul ilustrat. Note: codul verifică o matrice afină 4×4 finită,
respinge reflexiile și cazurile degenerat numeric. Convenția este
`Rz(roll) Ry(yaw) Rx(pitch)`, cu vectori coloană. Pentru referința neutră,
folosește `R_neutruᵀ R_curent`. La singularitate marchează gimbal lock.
Surse: `head_pose.py:24`, `:50`, `:64`. Nu atribuiți acestui cod solvePnP
sau precizie unghiulară validată pe persoane.

### Slide 8. EAR descrie deschiderea geometrică a ochiului

Formula editabilă:

`EAR = (‖p2−p6‖ + ‖p3−p5‖) / (2‖p1−p4‖)`

Text: șase repere în pixeli, raport fără unitate, separat pentru fiecare ochi.
Vizual: schemă a celor șase puncte și, dacă există, captura reală cu EAR.
Note: conversia coordonatelor normalizate în pixeli păstrează proporțiile
pe imagini dreptunghiulare. Un singur EAR mic nu stabilește automat o clipire.
Detecția temporală cere praguri și durată. Surse: `eye_features.py:62`,
`temporal_analysis.py`. „Stâng/drept” se referă la subiect.

### Slide 9. Irisul folosește reperul local al ochiului

Text: media punctelor conturului irisului furnizează centrul. Axele locale
urmează canthusurile și deschiderea pleoapelor. Rezultatul este normalizat
la lățimea și apertura ochiului.

Vizual: schemă cu axele locale x/y. Note: iris_center normalizat la imagine
și iris_position local sunt mărimi diferite. CSV-ul exportă iris_position.
gaze_delta cere referință neutră. Ocluziile, apertura insuficientă și reperele
invalide produc indisponibilitate. Poziția irisului nu este un punct calibrat
al privirii pe ecran. Sursă: `eye_features.py:73`.

### Slide 10. Analiza temporală agregă măsurători valide

Text: ferestre de 5, 10 și 30 s, continuitate pe track, tratarea golurilor.
Clipirile folosesc histerezis și praguri individuale de închidere/redeschidere.

Vizual: graficul EAR din CSV real, păstrând golurile. Note: configurația
implicită limitează gap-ul la 500 ms și duratele candidate la 40–800 ms.
Pragurile de blink sunt implicit absente, deci nu promiteți evenimente
pozitive fără profil. Smoothing-ul implicit este `none`. Valorile de prag
sunt convenții ale experimentului, nu adevăr fiziologic universal.
Un clip de circa zece secunde poate avea acoperire parțială pentru ferestrele
mai lungi. Rata clipirilor cere minimum zece secunde de durată validă în
configurația curentă și poate rămâne N/A chiar dacă graficul EAR are valori.
Surse: `temporal_analysis.py:22`, `:171`, `calibration.py`.

### Slide 11. Interfața și exportul păstrează disponibilitatea

Text: preview asociat cadrului, unghiuri și ochi cu unități explicite,
CSV per rulare și grafice care păstrează lipsurile.

Vizual: captură manuală a caracteristicilor, dacă este furnizată. Captura
disponibilă a dashboardului pe date reale trebuie etichetată „randare Qt
offscreen pe CSV real”. Note: proba anterioară are 300 cadre, 287 asociate,
zero erori. 287/300 măsoară disponibilitatea în acea rulare, nu accuracy-ul
unui model. Așteptați rezultatele manuale înainte de a declara toate butoanele
acceptate. Surse: `demo-readiness.md`, `ui/source_card.py`, `facial_export.py`.

### Slide 12. Responsabilități și limite ale versiunii prezentate

Text: P1 pentru caracteristicile faciale, P2 pentru execuție, P3 pentru
interacțiune și afișare. Contractele și integrarea aparțin fluxului comun.
Vizual: tabel compact din inventarul de mai jos.
Note: demonstrația prezintă geometrie observabilă. Experimentele tabulare și
MobileNet/ROI rămân offline și nu activează niveluri de engagement în UI.
Modelele existente nu au trecut toate criteriile. Generalizarea, evenimentele
fiziologice și atenția cognitivă au nevoie de referințe independente.

Anexă opțională pentru întrebări: rapoartele ML Stage12–14, cu cohortele și
criteriile lor. Nu transformați scorurile validation în funcții demonstrate
ale aplicației. Nu este necesar un slide ML în fluxul principal de imagistică.

## 4. Inventarul modulelor și responsabilitățile P1/P2/P3

Inspecția AST actuală numără **91 fișiere Python de pachet**, inclusiv modulele
de inițializare: 34 în rădăcina pachetului, 26 sub `ai`, 11 `video`, 10 `engine`,
7 `ui` și 3 `examples`. Numărul include cod legacy și offline, fără a afirma
că toate modulele rulează în demo. Inventarul complet cu hashuri și simboluri
publice este în `artifacts/presentation-image-processing-20261213/module-inventory.json`.
Inventarul istoric de 65 module din `system-module-inventory.md` are altă dată
și alt domeniu. Nu folosiți cele două totaluri ca măsură a contribuției umane.

| Responsabilitate | Module principale | Intrare și ieșire | Stare pentru prezentare |
|---|---|---|---|
| P2 captură și ceas | `video/sources.py`, `video_processor.py` | Fișier, cadru BGR, frame/time | Executate nativ |
| P2 detecție și track | `video/preprocessing.py`, `video/tracking.py` | BGR, casete, cropuri, track_id | Executate nativ |
| P2 lifecycle și concurență | `engine/controller.py`, `workers.py`, `scheduler.py`, `stats.py` | Start/Stop, run_id, cozi, rezultate | Două capturi native prin API; P3 multi-tab separat testat cu mocks |
| Integrare P1–P2 | `engine/facial.py`, `facial_features.py` | Același FramePacket, asociere, rezultat geometric | Executată nativ; nu atribuiți exclusiv unei persoane |
| P1 landmarks | `face_landmarker.py` | RGB intern, landmarks și matrice | Executat nativ, model local existent |
| P1 cap | `head_pose.py` | Matrice 4×4, unghiuri în grade | Ieșiri observate, eroare externă nevalidată |
| P1 ochi | `eye_features.py` | Landmarks și rezoluție, EAR/iris | Ieșiri observate, privire pe ecran nevalidată |
| P1 temporal și calibrare | `temporal_analysis.py`, `calibration.py` | Măsurători și profil, ferestre/evenimente | Cod și teste disponibile; evenimente umane independente nevalidate |
| P3 UI | `ui/main_window.py`, `source_card.py`, `history.py`, `orientation_trend.py` | Rezultate/context, preview și valori | Geometrie observată în fereastra Windows; acceptarea manuală detaliată lipsește |
| Dashboard și export | `ui/experimental_dashboard.py`, `dashboard_data.py`, `facial_export.py` | CSV, grafice, disponibilitate | Date reale randate offscreen și teste software |
| Comun | `contracts.py`, `config.py`, `desktop.py` | Contracte, parametri, compoziție | Păstrate în versiunea fixată |
| Orientare experimentală | `ai/visual_orientation.py`, `orientation_export.py` | Referință neutră și geometrie | Separată de modelul ML și de atenția cognitivă |

### Proveniența contribuțiilor

[Auditul existent](presentation-contributions-audit.md) documentează rolurile
Artiom/P1, Ilie/P2 și Ema/P3, plus integrarea comună. Am reverificat existența
commit-urilor și metadatele autorilor relevante, fără a modifica referințe Git:

| Rol documentat | Dovezi Git existente | Interpretare prudentă |
|---|---|---|
| Artiom / P1 | `6c2e44c`, `ad83d46`, `878a9f0`, `fea8d01`, `f4fcfc6` | Livrări pentru MediaPipe, geometrie și temporal, conform patchurilor auditate |
| Ilie / P2 | `dfea4b2`, `58d8a91` | Extensii de motor, detecție/tracking, captură și lifecycle |
| Ema / P3 | `86e5a90`, `1141705`, `3072d65` | Formular, tratarea datelor lipsă și integrarea interfeței |
| Comun / integrare | `desktop.py`, contracte, adaptor geometric, sincronizare și teste de integrare | Include template și lucru asistat de agent. Nu este autorat individual exclusiv |

Autorul unui commit și responsabilitatea unui modul nu dovedesc cine a tastat
fiecare linie. Echipa confirmă contribuțiile personale înainte de formulări
precum „am implementat singur”. Nu afișați procente de muncă deduse din linii.

## 5. Diagrame existente și copii conservate

| Diagramă | Sursă | Utilizare |
|---|---|---|
| Arhitectura completă | [system-architecture.mmd](diagrams/system-architecture.mmd) | Roluri, threaduri, stocare și moduri alternative, pentru anexă |
| Fluxul video | [video-data-flow.mmd](diagrams/video-data-flow.mmd) | FramePacket, geometrie, ramura P1 opțională, Stop/EOF |
| Protocol C/D/V | [experimental-validation.mmd](diagrams/experimental-validation.mmd) | Infrastructura de validare, fără a afirma execuție umană confirmată |
| Flux simplificat pentru această prezentare | [image-processing-demo.mmd](diagrams/image-processing-demo.mmd) | Captură, ramuri YuNet/MediaPipe, asociere și caracteristici |

Primele trei sunt existente și au copii byte-identice în pachetul local.
Ultima este o schemă nouă de explicație, construită din codul actual.
Sursele Mermaid sunt editabile. În PowerPoint, recreați schema principală
prin forme și conectori editabili, cu aceeași semantică. Ramura RealPredictor
din diagramele ample este opțională și inactivă în demonstrația curentă.

## 6. Capturi conservate și lipsuri explicite

Pachet local: `artifacts/presentation-image-processing-20261213/`.
`asset-manifest.json` înregistrează calea originală, copia, SHA256,
dimensiunile și tipul de probă. Copiile sunt identice, fără retușare.

| Copie | Tip verificat și legendă necesară |
|---|---|
| `images/ui-startup.png` | UI Windows istoric înainte de pornire. Nu este captura noii verificări manuale |
| `images/ui-preview.png` | Preview Windows pe control tehnic fără persoane |
| `images/ui-eof.png` | EOF Windows pe control tehnic, geometrie N/A |
| `images/ui-dashboard.png` | Dashboard Windows istoric pe control tehnic fără fețe |
| `images/real-csv-dashboard.png` | Randare Qt offscreen pe CSV real, 300 rânduri. Nu este screenshot manual Windows |

**Nu am identificat încă folderul capturilor noii verificări manuale** și nu
există în acest pachet o captură manuală confirmată cu preview facial și
valori disponibile din acea verificare. Rezultatele native cu geometrie
observată anterior nu completează automat această lipsă de fișier.

Pentru completare, capturile operatorului trebuie asociate cu rolul lor:
UI inițială, preview, caracteristici cu frame/time, Stop/EOF și dashboard.
Păstrați fișierul original, data, versiunea și run_id dacă sunt cunoscute.
Un screenshot singur nu demonstrează lipsa erorilor pe întregul flux.
Nu copiați fotografii personale fără legătură cu demonstrația și nu includeți
imagini/clipuri de participanți în Git.

## 7. Funcții demonstrate și experimente offline

| Zonă | Dovezi existente | Cum o prezentăm |
|---|---|---|
| Captură, YuNet, MP, geometrie | Run-uri native și observații Windows anterioare | Procesare efectivă a imaginilor, cu disponibilitate și limite |
| Lifecycle și două surse P2 | Probă API nativă, trei run-uri | Verificare de motor; demonstrația multi-sursă vizibilă cere confirmare separată |
| Dashboard | CSV real și randare offscreen, teste UI | Procesare și vizualizare de măsurători; acceptarea butonului manual se documentează separat |
| Mendeley tabular | Pachet și rapoarte Stage9 | Experiment offline, intrări incompatibile semantic/numeric cu exportul curent |
| DAiSEE geometric și MobileNet/ROI | Etape 10–14, metrici și audit de etichete | Cercetare offline. Niciun model nu a trecut toate criteriile |
| GRU pentru noua direcție DAiSEE | Ipoteză de cercetare condiționată | Nu este un experiment nou executat și nici funcție activată în demo |

Datele brute, checkpointurile, ponderile și cache-urile nu intră în pachetul
materialelor. Nu se face push/merge și nu se schimbă branchurile colegilor.
Acceptarea unei demonstrații software și validarea unui construct cognitiv
au protocoale și dovezi diferite.

## 8. Surse pentru notele prezentatorului

Codul local fixează comportamentul implementării. Referințele externe explică
bibliotecile, fără a transfera benchmarkurile lor asupra aplicației noastre:

- [OpenCV, FaceDetectorYN/YuNet](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html).
- [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python).
- [Head pose și convenții locale](head-pose.md), [geometria ochilor](eye-features.md).
- [Analiza temporală](temporal-analysis.md), [readiness și rezultate](demo-readiness.md).
- [Auditul ML](ml/stage14-data-quality-audit.md) și [decizia de cercetare](ml/stage14-research-decision.md).

Materialele istorice `presentation-stage-outline.md`, `presentation-speaker-notes.md`
și `presentation-technical-appendix.md` rămân conservate. Unele afirmații despre
branch, module sau inexistența modelelor offline descriu data lor veche.
Pentru starea actuală folosiți acest document și rapoartele Stage14.
