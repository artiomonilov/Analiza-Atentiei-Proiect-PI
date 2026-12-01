# Note orale și pregătirea vorbitorilor

Propunere pentru cele șapte slide-uri, 19 noiembrie 2026. Total: aproximativ
7 minute. Textele folosesc rolurile și proveniența documentată, fără autorat
personal exclusiv. Echipa confirmă atribuirea înainte de folosirea formulărilor
„am implementat eu”. Nu există încă o prezentare PPTX.

## Slide 1: Artiom, 30 s

„Proiectul nostru se numește Analiza atenției și angajamentului audienței.
Lucrăm în trei direcții: P1 pentru date și analiză AI, P2 pentru motorul video
și P3 pentru interfață. Prezentăm etapa aplicației desktop integrate.
Vom arăta contribuțiile documentate ale fiecărui flux și rezultatul comun,
apoi vom delimita verificarea software de evaluarea pe persoane.”

**De arătat:** titlul și rolurile. Nu adăugați universitatea, grupa sau nume
complete neconfirmate. **Tranziție:** „Mai întâi precizăm obiectivul și ce
poate susține versiunea actuală.” **Surse:** specificație, audit G0–G7.

## Slide 2: Artiom, 40 s

„Obiectivul inițial este o aplicație care gestionează video și afișează estimări
de angajament evaluate. În această etapă avem capturarea, analiza geometrică
a feței și instrumentele experimentale. Măsurăm orientarea capului, EAR și
poziția aproximativă a irisului, apoi le analizăm în timp. Predictorul de
angajament are infrastructura de încărcare pregătită, însă nu avem aici un
pachet antrenat și validat de prezentat. Orientarea capului sau o clipire
nu demonstrează singure atenția cognitivă.”

**De arătat:** diferența dintre obiectivul inițial și etapa demonstrată.
**Tranziție:** „Aceste componente sunt conectate printr-un singur motor video.”
**Surse:** audit P1, ai/predictor.py, temporal_analysis.py, specificație F1–F9.

## Slide 3: Ilie, 60 s

„Interfața P3 primește un motor în constructor și îi trimite comenzi.
Controllerul P2 pornește un worker pentru sursa aleasă. Numai P2 deține
captura. Cadrul are identificator și timp al sursei, iar YuNet produce
detecțiile și decupajele. Analiza geometrică MediaPipe folosește cadrul
întreg. Din aceeași inferență obținem head pose și eye features, apoi actualizăm
analiza temporală. În paralel logic, decupajele pot forma secvențe pentru
predictorul separat de angajament, executat de un singur worker P1.
UI primește mesaje Qt și o pereche de imagine și geometrie din același cadru.
Lipsa predictorului de angajament produce MODEL_UNAVAILABLE și permite
continuarea geometriei. Exporturile sunt făcute de workerul existent.”

**De arătat:** două trasee distincte după cadrul P2. „În paralel logic” nu
înseamnă că fiecare apel geometric are un worker AI global separat. MediaPipe
rulează serial în SourceWorker, per sursă/run. **Surse:** anexa, ADAPT/ENGINE.
**Tranziție:** „Artiom explică măsurătorile și evaluarea lor.”

## Slide 4: Artiom, 80 s

„În fluxul P1, adaptorul MediaPipe extrage landmarks și matricea facială.
Reutilizăm un model existent, nu susținem că am antrenat MediaPipe.
Pentru orientarea capului, modulul separă rotația de scalare și translație
și calculează unghiuri în grade, cu o convenție documentată. Pentru ochi,
calculăm EAR separat și poziția irisului în reperul local al ochiului.
Calibrarea oferă referințe neutre și praguri individuale de clipire.
Analiza temporală gestionează ferestre și întreruperi de date.
Infrastructura experimentală include dashboardul, adnotări și separarea
C01 pentru calibrare, D01 pentru dezvoltare și V01 pentru evaluarea finală.
Configurarea se fixează înainte de V01. Există și Data Layer, fabrici mean/GRU,
packaging și RealPredictor. Acestea verifică intrările și absența modelului,
dar nu înlocuiesc antrenarea pe date autorizate și evaluarea reală.”

**De arătat:** modulele și statutul predictorului. Dashboardul este fluxul
experimental P1. Adaptorul la P2 și afișarea în MainWindow sunt integrare comună.
**Surse:** G1–G3/G6, TA/TG/TT/TX. **Tranziție:** „P2 asigură alimentarea
acestor module cu cadre și timpi coerenți.”

## Slide 5: Ilie, 70 s

„Contribuțiile P2 documentate extind motorul comun cu citire video reală,
YuNet, decupaje, tracking și secvențe. Mai există cod pentru cameră și flux
de rețea, reconectare și statistici de execuție. Captura nu rulează în firul
interfeței. Separăm identificatorul sursei de cel al rulării, al cererii și al
trackului. Trackul este temporar și nu reprezintă identitatea unei persoane.
În etapa de integrare am consolidat limitele cozilor, confirmarea rezultatelor,
expirarea trackurilor și eliberarea capturii înainte de restart. Aceste
corecții sunt contribuții comune și nu le atribuim integral branchului Ilie.
Testele verifică oprirea, EOF, rezultate întârziate și izolarea surselor.
Testarea camerelor fizice, a rețelei și a sesiunilor lungi rămâne necesară.”

**De arătat:** un request cu sursă/run/request/track și fluxul său. Nu promiteți
un FPS universal. **Surse:** G4/G6, TP/TI, engine/stats.py. **Tranziție:**
„Interfața transformă aceste mesaje într-un flux utilizabil pentru operator.”

## Slide 6: Ema, 80 s

„În partea P3, contribuțiile documentate pe branchul Ema extind formularul
sursei, alegerea fișierului și afișarea rezultatelor. Actualizările includ
rezultatele reale și marcarea simulării. În etapa de integrare, componentele
P1, P2 și P3 au fost conectate într-o aplicație unificată. Modul REAL se deschide
cu sursele oprite. Operatorul selectează videoclipul, modelul local și eventual
profilul individual, apoi pornește analiza. Preview-ul și overlay-ul folosesc
date din același cadru verificat. Cardurile arată unghiuri, EAR, irisuri,
caracteristici temporale și calitatea datelor. Valorile lipsă apar N/A.
Putem opri, reporni, opera surse separate, consulta istoricul și exporta.
Butonul dashboard deschide instrumentul experimental existent. Filele,
geometria sincronizată și aceste exporturi sunt adaptări comune, nu contribuții
individuale deduse doar din responsabilitatea P3.”

**De arătat:** completed.png cu legenda de material tehnic fără fețe. Nu
afirmați că poza conține estimări head pose disponibile. Interfața folosește
patru taburi, nu o grilă simultană. **Surse:** G5/G7, TU, inventarul vizual.
**Tranziție:** „Rezultatul etapei este integrarea software, cu limitele următoare.”

## Slide 7: Ema, 60 s

„Versiunea curentă poate opera un videoclip din UI, analiza geometria prin P2,
exporta rezultatele și deschide dashboardul. Auditul a rerulat selecția de teste:
334 au trecut, iar trei teste de antrenare și checkpoint au fost deselectate
explicit. În log persistă un diagnostic nativ Windows/OpenCV care trebuie
investigat, deși pytest a continuat și a returnat cod zero. Demonstrația Windows
documentată folosește un clip tehnic fără persoane, cu Stop și restart.
Aceste verificări nu oferă o acuratețe a atenției umane. Urmează confirmarea
contribuțiilor, finalizarea istoricului UI, verificările pe hardware și un pilot
autorizat C01/D01/V01. Predictorul de angajament necesită ponderi și evaluare
reală înainte de rezultate academice despre performanța lui.”

**De arătat:** totalul actual și pașii următori. **Surse:** anexa tehnică,
auditul restanțelor, native-ui-final/verified.json. **Încheiere:** invitați
întrebările, fără afirmații despre monitorizare sau evaluarea automată a studenților.

## Pregătire individuală pentru întrebări

### Artiom: P1 și evaluare

**Ce ai reutilizat și ce oferă codul proiectului?**
MediaPipe și YuNet sunt modele existente. Proiectul oferă adaptoare, calcule
geometrice, calibrare, analiză temporală, contracte și infrastructură experimentală.
Mean/GRU folosesc arhitectura legacy și fabrici configurabile. Atribuirea personală
se sprijină pe patchuri și confirmarea echipei, nu pe existența unui nume de branch.

**Cum funcționează EAR și clipirea?**
EAR compară distanțe verticale cu lățimea ochiului, în pixeli corectați pentru
dimensiunea imaginii. TemporalAnalyzer folosește praguri individuale de închidere
și redeschidere plus limite de durată și gap. Fără praguri, clipirile sunt N/A.

**Puteți estima punctul de pe ecran sau atenția?**
Poziția irisului este un indicator geometric local. Nu este o coordonată pe
ecran și nu este etichetă de atenție. Unghiurile capului nu demonstrează direcția
exactă a privirii. Ar trebui un protocol și referințe independente pentru asemenea evaluare.

**Aveți un model antrenat?**
MediaPipe/YuNet și modelul de expresii din cache sunt modele preexistente.
Nu avem un pachet de angajament antrenat și validat demonstrat în livrarea curentă.
Un manifest care declară trained=true nu dovedește singur evaluarea științifică.

**Care este dificultatea și următorul pas?**
Sincronizarea, lipsurile și separarea calibrării de evaluare. Urmează date
autorizate, referințe independente, un pachet P1 evaluat și un pilot C/D/V fixat anterior.

### Ilie: P2 și integrare

**De ce un singur proprietar al capturii?**
P2 păstrează cadrele, timestampurile și ciclul de viață în același flux.
UI primește date și nu deschide al doilea VideoCapture. Procesorul Artiom
separat nu rulează în paralel pe aceeași sursă în modul integrat.

**Ce se întâmplă dacă modelul este lent?**
Schedulerul păstrează cereri limitate și le înlocuiește pe cele vechi în așteptare.
Un rezultat P1 neconfirmat blochează acumularea altor rezultate în ledger.
Geometria rulează serial per sursă, iar mailboxul UI păstrează ultima pereche.
Nu afirmăm că toate cadrele live sunt păstrate sau că există performanță garantată.

**Cum evitați rezultatele de după Stop?**
Controllerul invalidează run_id, schedulerul și mailboxurile. Un rezultat vechi
nu poate închide o cerere nouă. Restartul așteaptă eliberarea capturii anterioare.
Procesarea nativă deja începută se închide cooperativ, fără anulare forțată.

**Ce înseamnă timpul?**
Fișierul folosește POS_MSEC valid și fallbackuri explicite. Live folosește
monotonic. Timpii de procesare și de așteptare sunt măsurați separat de timpul media.
Metadatele VFR/backend pot fi imperfecte, iar fallbackul rămâne vizibil.

**Ce rămâne de verificat?**
Camerele și protocolul de rețea pe echipamentul țintă, durata lungă și resursele.
Corecțiile de integrare și diagnosticul Windows/OpenCV trebuie revizuite cu echipa.

### Ema: P3 și demonstrație

**Ce vine din branchul Ema?**
Extensiile MainWindow pentru formular, selector media, mesaje și rezultate reale
în 86e5a90, 1141705 și 3072d65. SourceCard, overlay-ul sincronizat, patru taburi
și exportul geometric provin din integrarea comună. Istoricul de bază există în șablon.

**Cum funcționează Signal/Slot fără captură în UI?**
MainWindow primește motorul în constructor. Trimite Start/Stop și consumă
semnalele controllerului. Un QTimer ia ultimul preview sincronizat. QImage copiază
bufferul BGR înainte de randare, iar actualizările widgeturilor rămân în firul Qt.

**Ce arată MODEL_UNAVAILABLE și N/A?**
MODEL_UNAVAILABLE indică absența/incompatibilitatea predictorului de angajament.
N/A poate indica lipsa feței, a irisului, a calibrării ori o asociere nevalidă.
Acestea sunt stări tehnice. Valoarea zero, când este validă, rămâne o valoare numerică distinctă.

**Dashboardul este altă aplicație care trebuie pornită manual?**
Pentru operarea normală există o singură comandă. După finalizarea exportului,
butonul deschide dashboardul experimental existent în același proces, fără
atașare video automată. Pentru studiu aprofundat poate fi folosit și separat.

**Ce rămâne înainte de prezentare?**
Confirmarea atribuției, repetiție pe laptopul final, material autorizat și
verificarea unei sesiuni cu geometrie disponibilă. Capturile actuale sunt fără fețe.

## Scenariu de demonstrație, după cele 7 slide-uri

1. Porniți launcherul din anexa tehnică. Arătați că nu pornește webcamul automat.
2. Alegeți explicit materialul autorizat. Clipul tehnic existent fără fețe este
   suficient pentru progres, N/A, Stop, restart și EOF, cu această explicație.
3. Arătați MODEL_UNAVAILABLE și faptul că analiza geometrică/exportul continuă.
4. După închiderea workerului, deschideți exportul în dashboard. Pentru clipul
   tehnic graficele sunt N/A, nu grafice de atenție sau exemple de predicții corecte.
5. Dacă există ulterior o captură cu față autorizată, confirmați profilul,
   convențiile și proveniența înainte de a o introduce în prezentare.

Nu executați antrenare, download sau schimbări de praguri în timpul demo-ului.
Pregătiți local capturile existente pentru situația în care demonstrația live nu reușește.

## Formulări care cer corectare înainte de prezentare

| Afirmație de evitat | Formulare susținută de dovezi |
|---|---|
| „Am măsurat precis atenția” | „Calculăm geometrie și pregătim validarea experimentală” |
| „Avem 334 rezultate AI corecte” | „334 teste software au trecut, cu trei teste excluse explicit” |
| „Ilie a reparat toate cozile” | „Ilie a extins motorul, iar integrarea comună a consolidat limitele și izolarea” |
| „Ema a scris toate interfețele” | „Ema a extins MainWindow, iar dashboardul experimental provine din fluxul P1” |
| „Artiom a antrenat MediaPipe” | „Proiectul reutilizează un model MediaPipe local prin adaptorul P1” |
| „Fiecare linie din branchul meu îmi aparține” | „Arătăm patchurile documentate și confirmăm contribuțiile comune cu echipa” |
