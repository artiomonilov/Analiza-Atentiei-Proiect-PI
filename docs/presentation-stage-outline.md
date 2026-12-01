# Prezentare de etapă: structură propusă pentru 7 slide-uri

Versiune pentru aprobarea echipei, 19 noiembrie 2026. Nu există PPTX generat.
Durată principală propusă: **7 minute**, cu eventuală demonstrație de 60–90 s
după slide-ul 7. Rolurile de prezentator sunt propuneri, nu probe de autorat.

Regula de atribuire: „Artiom/P1”, „Ilie/P2”, „Ema/P3” indică rolul și livrările
documentate în Git. Adaptările G6/G7 din audit se prezintă drept integrare comună.
Echipa aprobă atribuirea înainte de transformarea documentelor în PowerPoint.

## Slide 1: Analiza atenției și angajamentului audienței

**Mesaj principal:** prezentăm etapa aplicației desktop integrate și contribuțiile documentate.

**Text pe slide, 4 idei:**

- Prototip desktop local pentru analiza video
- Artiom: P1, date și analiză AI
- Ilie: P2, motor video și execuție
- Ema: P3, interfață și operare

Subtitlu de etapă: „Integrare funcțională și pregătirea validării experimentale”.
Numele instituției, disciplinei, grupei și numele complete se adaugă numai după confirmare.

**Vizual:** titlu simplu și numele echipei. Fără imagini de persoane sau grafică
care sugerează măsurarea unei stări psihologice.

**Dovezi:** specificația proiectului §1/§4, planning/00, auditul contribuțiilor G0–G7.

**Text oral scurt:** „Am împărțit proiectul în analiza datelor, motorul video și
interfață. Prezentăm ce funcționează în aplicația integrată și ce trebuie încă
validat. Contribuțiile comune rămân marcate separat de livrările fiecărui branch.”

**Durată / prezentator:** 30 s, Artiom. Note extinse: speaker-notes, slide 1.

## Slide 2: Problema și obiectivele etapei

**Mesaj principal:** etapa actuală produce măsurători geometrice și o bază de evaluare reproductibilă.

**Text pe slide, 4 idei:**

- Operarea surselor video dintr-o singură interfață
- Orientarea capului și geometria ochilor pe cadre
- Caracteristici temporale, calibrare și export
- Predictor de angajament antrenat: livrare încă nedemonstrată

**Vizual:** două coloane text scurte: „Obiectiv inițial” și „Etapa demonstrată”.
Inițial: estimări de angajament evaluate. Acum: captură, geometrie și instrumente
experimentale. Limita vizibilă: „Geometria singură nu demonstrează atenția cognitivă”.

**Dovezi:** specificația F1–F7 și T1–T10, audit P1/P2/P3, `ai/predictor.py`,
`engagement.py`, `temporal_analysis.py`. F8/F9 sunt obiective vechi de reconfirmat,
fără clasificator/voting validat în această versiune.

**Text oral scurt:** „Scopul inițial include un predictor evaluat de angajament.
Am integrat capturarea video și analiza geometrică, iar modelul de angajament
poate lipsi fără să oprească această analiză. Nu deducem atenția unei persoane
dintr-o singură orientare a capului sau din poziția irisului.”

**Durată / prezentator:** 40 s, Artiom.

## Slide 3: Arhitectura aplicației integrate

**Mesaj principal:** P2 deține captura, iar geometria și predictorul de angajament au trasee distincte.

**Text pe slide, 4 idei:**

- P3 trimite comenzile către controllerul injectat
- P2 citește cadrele și păstrează timpul sursei
- Aceeași inferență MediaPipe alimentează head pose și eye features
- Rezultatele ajung în UI și în exporturile experimentale

**Vizual editabil propus:** diagrama următoare, simplificată pentru slide.
Nu reprezintă autorat exclusiv al tuturor componentelor unui rol.

```mermaid
flowchart LR
 U[Utilizator] --> UI[P3: MainWindow]
 UI --> P2[P2: controller și SourceWorker]
 P2 --> F[Cadru P2 și timestamp]
 F --> G[MediaPipe, head, eyes, temporal]
 F --> S[Crop și secvențe]
 S --> P[Worker predictor P1 opțional]
 G --> R[Pereche cadru și geometrie]
 R --> UI
 G --> X[CSV și dashboard existent]
 P --> Q[PredictionResult sau MODEL_UNAVAILABLE]
 Q --> UI
```

**Dovezi:** `desktop.py:create_real_engine`, `engine/workers.py:SourceWorker`,
`engine/facial.py:FacialAnalysisSession`, `facial_features.py:AnalyzedPreview`,
`engine/controller.py`, anexa tehnică. Responsabilitatea funcțională este P1/P2/P3,
iar conectarea și corecțiile sunt comune, G6/G7.

**Text oral scurt:** „Interfața nu deschide camera și nu apelează direct modelul.
P2 livrează cadrul și timestampul. Din același rezultat MediaPipe calculăm
orientarea capului și ochii. Predictorul de angajament primește secvențe pe o
cale separată. Dacă lipsește, UI afișează MODEL_UNAVAILABLE și geometria continuă.”

**Durată / prezentator:** 60 s, Ilie.

## Slide 4: Artiom / P1: analiză facială și evaluare

**Mesaj principal:** fluxul P1 documentat oferă măsurători geometrice și infrastructură de model/evaluare.

**Text pe slide, 5 idei:**

- Adaptor MediaPipe, head pose, EAR și irisuri
- Ferestre temporale și clipiri cu praguri individuale
- Profile de calibrare și separarea C01/D01/V01
- Dashboard experimental, adnotări și rapoarte
- RealPredictor și packaging pregătite, fără model de angajament validat furnizat

**Vizual:** schemă editabilă cu denumirile modulelor sau fragment de cod mic,
lizibil, din `head_pose.py`/`eye_features.py`. Captura disponibilă a dashboardului
arată N/A și trebuie etichetată „date tehnice fără fețe”. Un exemplu foto cu
geometrie disponibilă necesită material autorizat și captură reală suplimentară.

**Dovezi:** audit G1–G3, TA/TG/TT/TX. `ad83d46` adaugă head_pose, `878a9f0`
adaugă eye_features, `f4fcfc6` temporal, `51597bc` infrastructura P1 și experimentală.
Modelele MediaPipe/YuNet sunt reutilizate. Dashboardul experimental provine din
fluxul P1, nu din MainWindow Ema. Adaptorul la P2 este contribuție comună G6.

**Text oral scurt:** „În fluxul P1 avem adaptorul pentru un model MediaPipe
existent și calculele geometrice proprii. Profilele neutre și pragurile de
clipire sunt individuale. Pentru experimente separăm calibrarea de dezvoltare
și de validarea finală. RealPredictor poate încărca un pachet valid, dar nu
prezentăm încă un model propriu de angajament antrenat și evaluat.”

**Durată / prezentator:** 80 s, Artiom.

## Slide 5: Ilie / P2: captură și motor de execuție

**Mesaj principal:** extensiile P2 documentate gestionează sursele și procesarea în fundal.

**Text pe slide, 4 idei:**

- Fișiere video, detecție YuNet și decupaje
- Tracking și formarea secvențelor pentru predictor
- Controller, workers și statistici ale execuției
- Integrarea comună întărește limitele cozilor și izolarea după restart

**Vizual:** traseul unei cereri, cu `source_id`, `run_id`, `request_id` și
`track_id` ca identificatori distincți. Captura processing.png poate fi folosită
pentru preview tehnic, cu mențiunea „clip fără persoane”.

**Dovezi:** dfea4b2, 58d8a91, G4, INPUT/ENGINE, TP. G6/TI pentru corecțiile
run/ack, bugete, timebase, release și asociere MP/YuNet. Nu atribuiți aceste
corecții exclusiv lui Ilie. Codul cameră/rețea există, validarea fizică rămâne deschisă.

**Text oral scurt:** „P2 citește sursa în afara firului interfeței, detectează
fețele și formează secvențele. Fiecare rezultat păstrează legătura cu sursa și
rularea lui. În integrarea comună am consolidat cozile și restartul, astfel
încât rezultatele vechi să nu afecteze o analiză nouă. Camerele și rețeaua
trebuie încă verificate pe echipamentele de prezentare.”

**Durată / prezentator:** 70 s, Ilie.

## Slide 6: Ema / P3: interfață și operare

**Mesaj principal:** formularul și afișarea Ema constituie baza operării, extinsă în integrarea comună.

**Text pe slide, 4 idei:**

- Formular, selector media și comenzi de operare
- Rezultate reale și simulate marcate distinct
- Preview și caracteristici faciale în aplicația integrată
- Istoric, export și acces la dashboard prin adaptările comune

**Vizual:** completed.png, captură Windows a aplicației, cu legenda
„Clip tehnic fără persoane. Geometrie N/A. Predictor P1 indisponibil”.
Pentru lizibilitate se poate decupa ulterior formularul și zona rezultatelor,
menținând legenda. Nu se înlocuiesc câmpurile N/A cu valori inventate.

**Dovezi:** G5 pentru 86e5a90/1141705/3072d65. G7 pentru SourceCard, mod REAL
conectat la motor, profil per sursă, overlay sincronizat, patru taburi și exporturi.
ResultHistory de bază provine din G0. Teste TU. Captura dovedește existența UI,
nu că toate adaptările au fost scrise individual de Ema.

**Text oral scurt:** „Contribuțiile documentate pe branchul Ema extind formularul,
alegerea sursei și prezentarea rezultatelor. În etapa de integrare, componentele
P1, P2 și P3 au fost conectate într-o aplicație unificată. Aceasta adaugă
geometria, sursele separate și exportul către dashboard. Operatorul vede
clar datele indisponibile și poate opri sau relua procesarea.”

**Durată / prezentator:** 80 s, Ema.

## Slide 7: Rezultatul comun și pașii următori

**Mesaj principal:** integrarea software este demonstrabilă, iar evaluarea pe oameni rămâne etapa următoare.

**Text pe slide, 4 idei:**

- O aplicație locală pentru video, geometrie și export
- 334 teste software trecute, 3 deselectate explicit
- De validat: predictorul de angajament și măsurătorile pe persoane autorizate
- Urmează review, pilot C01/D01/V01 și verificări pe hardware

**Câmp numeric verificat:** rerularea acestui audit a raportat 334 passed,
3 deselected, exit 0, în 83.51 s. Cele 3 teste de training/checkpoint rămân
excluse explicit. Logul conține și diagnosticul nativ Windows/OpenCV cunoscut,
care nu este rezolvat. Smoke-ul Windows este anterior, pe același fingerprint,
cu artefactele și capturile reverificate acum, fără o nouă demonstrație manuală.

**Vizual:** completed.png sau o schemă simplă a celor două rezultate:
„integrare software” și „validare experimentală de realizat”. Dacă aceeași
captură este pe slide-ul 6, folosește aici text și totalul testelor, fără repetarea imaginii.
Mențiune tehnică vizibilă în notele slide-ului: diagnostic Windows/OpenCV cunoscut,
istoric Git UI nefinalizat și absența ponderilor P1 validate.

**Dovezi:** rerularea din anexă, native-ui-final/verified.json și summary-urile,
auditul restanțelor. Smoke-ul Windows a procesat 3 cadre până la Stop și 20 după
restart, fără fețe, cu export/dashboard. Nu reprezintă acuratețe de atenție.

**Text oral scurt:** „Putem demonstra operarea aplicației, procesarea prin P2,
exportul și deschiderea dashboardului. Verificările actuale folosesc date
tehnice și sintetice. Mai avem de validat măsurătorile pe înregistrări
autorizate și de furnizat un predictor de angajament evaluat. Confirmăm
contribuțiile și versiunea de cod înaintea prezentării finale.”

**Durată / prezentator:** 60 s, Ema, cu Artiom pentru întrebările despre validare.

## Împărțire și pregătire

| Membru | Slide-uri | Durată | Pregătire necesară |
|---|---|---|---|
| Artiom | 1, 2, 4 | 150 s | P1, limite, model disponibil vs adaptor, C/D/V |
| Ilie | 3, 5 | 130 s | Captură, două trasee AI, identificatori, Stop/Restart |
| Ema | 6, 7 | 140 s | Formular, stări, demo, export și delimitarea contribuțiilor comune |

Fiecare prezintă rolul, implementarea documentată, interfața cu restul aplicației,
o dificultate concretă și următorul pas. Pentru întrebări folosiți
[notele orale](presentation-speaker-notes.md) și [anexa tehnică](presentation-technical-appendix.md).
Păstrăm exact șapte slide-uri. Demo-ul live și răspunsurile detaliate pot urma
după ele, fără slide-uri obligatorii suplimentare.
