# Inventarul vizual al prezentării

Verificat la 19 noiembrie 2026 prin existență, metadate PNG, hashuri, fișiere
de proveniență și inspecție vizuală a capturii principale și dashboardurilor.
Nu s-au generat imagini, nu s-au retușat capturi și nu s-au deschis fotografii
personale fără permisiune. Fișierele existente sunt păstrate în locațiile lor.

## 1. Capturi ale aplicației integrate

Rădăcină exactă:
`C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/`.
Acestea sunt capturi programatice ale ferestrelor Qt reale în Windows, dintr-o
execuție anterioară pe clip tehnic fără persoane. Nu sunt imagini generate AI
și nu sunt dovezi de predicție corectă a atenției. Proveniența a fost reverificată
în audit, fără repetarea unei demonstrații manuale cu persoane.

| ID | Fișier existent | Dimensiuni / bytes | Ce dovedește / utilizare recomandată |
|---|---|---|---|
| V1 | startup.png | 1313×1055 / 48115 | UI REAL înainte de pornirea sursei. Rezervă pentru explicația operării la slide 6. |
| V2 | processing.png | 1313×1055 / 58317 | Preview tehnic și procesare înainte de Stop. Slide 5, dacă se dorește o imagine P2. |
| V3 | completed.png | 1313×1055 / 57397 | Formular, EOF, preview, MODEL_UNAVAILABLE și N/A. Imagine principală pentru slide 6. |
| V4 | dashboard.png | 1563×1055 / 41516 | Dashboard experimental cu 20 de rânduri D01 și grafice N/A. Slide 4 pentru infrastructura experimentală. |
| V5 | verified.json | 1389 bytes | Kind sintetic tehnic, fingerprint, două runuri, capturile și exit 0. Dovadă în notele slide-urilor, nu imagine de decor. |

Linkuri locale verificate:

- [V1, pornire](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/startup.png)
- [V2, procesare](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/processing.png)
- [V3, finalizare](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/completed.png)
- [V4, dashboard](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/dashboard.png)
- [V5, proveniență](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/verified.json)

Hashuri SHA256 pentru copierea ulterioară în PPT:

```text
startup.png    41bdb5b92aa5b61e81f682759489e1231c430ad688f3979ae3303b0437e5e737
processing.png 8c7c8b829c5312491bb8bebfbb30f46bafa749fa845500591ee5e12a2066c4f5
completed.png  8cc415004da6fd927516efbdb8f278361136440a7201dc688a65326c4985ee9f
dashboard.png  36db432b1afa4c48958a3fdc1863b5ed8d7707e373ee4ca5ce9add826f73fcf2
verified.json eb16b3ff9c3baa27ec618bbd4a00e056b9c5a4851e77180ba52f722249cad689
```

**Constatări vizuale:** V3 are text lizibil, card S01, cadru 19 la 3800 ms,
stare END_OF_SOURCE și lipsa feței. Unghiurile, EAR, irisurile și clipirile sunt
N/A. Indicatorul de FPS observat în acest smoke nu este benchmark general.
V4 are rol development și grafice goale marcate N/A, justificat de lipsa fețelor.
Capturile întregi au scroll și nu arată toate controalele simultan. Un crop
ulterior în PPT poate mări formularul sau rezultatele, fără schimbarea valorilor.

Legendă obligatorie pentru V2/V3/V4:
**„Execuție tehnică fără persoane. Geometrie indisponibilă în acest clip.
Predictorul de angajament nu este furnizat.”**

Unele capturi din directoarele offscreen intermediare au caractere pătrate,
deoarece backendul offscreen nu încărca fonturi. Nu se recomandă pentru slide-uri.
V1–V4 provin din platforma Windows normală, cu fonturi disponibile.

## 2. Exporturile care însoțesc capturile

Rădăcină:
`C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/runs/S01/`.

| Run / scenariu | measurements.csv | temporal.csv | blinks.csv | Alte fișiere verificate |
|---|---|---|---|---|
| ee4e405310af455c951fab2640ff5c3e, Stop | 3 rânduri / 1230 bytes | 9 rânduri / 12506 bytes | 0 evenimente / 110 bytes | summary.json, measurements.csv.experiment.json |
| ae3348f6b5994d9bb70b8c5a94ea3acc, restart și EOF | 20 rânduri / 5372 bytes | 60 rânduri / 82023 bytes | 0 evenimente / 110 bytes | summary.json, measurements.csv.experiment.json |

Exemplu exact de export disponibil:
[measurements.csv, run complet](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration/artifacts/native-ui-final/runs/S01/ae3348f6b5994d9bb70b8c5a94ea3acc/measurements.csv).
Rândurile includ source_id/run_id/frame_index/timestamp_ms/epoch/association,
availability și măsurătorile lipsă ca celule goale. 60 de rânduri temporale
reprezintă 20 cadre în trei ferestre, nu 60 de cadre.

Nu există în aceste CSV-uri un eveniment de clipire pozitiv sau un unghi real
disponibil. Nu se construiesc grafice cu valori artificiale pentru a umple slide-ul.
Receiptele au data_kind=unverified, iar V5 explică separat caracterul sintetic
tehnic. Sursa este clipul existent
`C:/Users/artio/Desktop/AnalizaAtentiei/artifacts/mvp_blank.avi`, fără persoane.
Nu este necesară copierea sa în documente sau Git.

## 3. Captură istorică C/D/V, separată de versiunea UI

Există și a fost inspectată:
[V6, comparație C/D/V](C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-integration/artifacts/p2-accepted-protocol/dashboard-comparison.png).

- Locație: worktree-ul vecin AnalizaAtentiei-integration, nu artifacts/ al UI.
- Dimensiuni: 1250×900. SHA256:
  `2568354b7dbe396007cbc488487f920a7041c634de894435d54f1d3799ed10ca`.
- Arată C01/calibration, D01/development și V01/validation, cu coverage 0 și
  metrici de unghi/clipiri N/A. Textele sunt lizibile.
- `p2-accepted-protocol/verified.json` declară D=20 cadre, V=10 și zero
  referințe independente. Calibrarea C este din semnale sintetice.
- Versiune de surse 7900f3…, diferită de 5b0334… a UI actuale.

Utilizare opțională pe slide 4, în locul V4, cu legenda
**„Verificare istorică a infrastructurii C/D/V pe date tehnice sintetice”**.
Nu se prezintă drept validare independentă pe persoane sau drept evaluare
finală a versiunii UI curente. Dacă este folosită V6, V4 poate rămâne în rezervă.

## 4. Diagrame și dovezi de cod, pregătite ca text editabil

| ID | Sursă exactă | Conținut / slide |
|---|---|---|
| D1 | docs/presentation-stage-outline.md, slide 3 | Mermaid simplificat cu P3, P2, geometrie, predictor opțional și export. Slide 3. |
| D2 | docs/presentation-technical-appendix.md, secțiunea 2 | Mermaid detaliat cu threaduri, capture, DTO, mailboxuri și export. Rezervă/Q&A. |
| D3 | src/audience_analysis/head_pose.py:24, :50, :64 | SVD, unghiuri și estimator. Fragment scurt de cod pentru slide 4, dacă nu avem foto autorizată. |
| D4 | src/audience_analysis/eye_features.py:62, :73 | EAR și estimator. Formula poate rămâne text nativ editabil, fără fotografie umană. |
| D5 | src/audience_analysis/contracts.py:135, :174 | Cerere/răspuns, ID-uri și interval. Slide 5 ca tabel nativ simplificat. |
| D6 | docs/presentation-contributions-audit.md | Matricea a 81 taskuri și G0–G7. Suport pentru atribuiri, nu tabel integral pe slide. |

Pentru PPT se vor folosi obiecte native editabile pentru diagramă/tabele,
nu imagini rasterizate ale codului sau capturi fabricate. Nu este necesar
un logo, stock photo sau imagine generată pentru a demonstra această etapă.

## 5. Materiale insuficiente și capturi de realizat ulterior

| Captură necesară | Cum se obține corect | Ce nu susține singură |
|---|---|---|
| Față cu head pose/EAR/iris disponibile | Operatorul selectează video autorizat în UI, confirmă profilul individual și salvează o captură reală cu timestamp și versiune | Nu demonstrează eroare unghiulară, gaze exact sau atenție |
| Grafic temporal cu EAR și clipire | Sesiune autorizată, praguri individuale, export și adnotare manuală independentă în dashboard | Un eveniment automat nu este ground truth |
| C/D/V pe persoane | Înregistrări separate după protocol, configurație fixată înainte de V și referințe documentate | ID-uri diferite sau hashuri diferite nu dovedesc singure independența semantică |
| Patru surse în operare | Patru surse explicit autorizate, verificare de resurse și identificatori; eventual un demo sintetic etichetat | Testul mock cu patru carduri nu este probă de performanță pe patru camere |
| Istoric detaliat și export vizibil | Dublu clic pe un rând real al aplicației și deschiderea CSV-ului corespunzător, fără date personale | Nu atribuie autoratul funcției doar persoanei care face demo-ul |
| Video de rezervă al demonstrației | Înregistrare a propriului flux autorizat și verificat de echipă | Nu înlocuiește evaluarea modelului |

Nu am identificat în setul V1–V6 o captură actuală cu geometrie facială
disponibilă sau curbe pozitive pe persoane autorizate. Alte fotografii locale
neînsoțite de dovada permisiunii nu sunt propuse pentru prezentare și nu au
fost inspectate aici. Capturile lipsă se realizează manual după acordul
echipei și autorizarea materialului, fără înlocuirea lor cu imagini generate AI.

## 6. Selecție recomandată pentru cele 7 slide-uri

1. Titlu și nume confirmate, fără imagine de persoane.
2. Text concis cu obiectivul inițial și etapa demonstrată.
3. D1 ca diagramă editabilă.
4. V4 sau V6, cu legenda tehnică și N/A vizibil, ori D3/D4 pentru algoritmi.
5. V2 și identificatorii D5, dacă textul rămâne lizibil.
6. V3, cu crop ulterior permis doar pentru lizibilitate și legenda păstrată.
7. Totalul testelor reverificate și pașii următori, fără repetarea aceleiași capturi.

În viitorul PPT se păstrează proveniența în note. Orice fotografie nouă cu
persoane, metrică nouă sau schimbare de versiune cere actualizarea acestui
inventar și a dovezilor înainte de prezentare. În acest task nu s-a creat PPTX.
