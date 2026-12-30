# Surse video în orientare-ui

Extensie pentru proiectul Python cu actualizarea Orientare_UI deja aplicată. Folosește mediul virtual, detectorul, modelul MediaPipe și configurația din proiect. Nu instalează alte pachete și nu modifică sursele originale.

## Pornire în Windows PowerShell

Extrage arhiva în folderul proiectului. Verifică dacă start-sources.ps1, surse_video și start-desktop.ps1 sunt în același director. Dacă ai deja o extensie cu aceleași nume, păstrează o copie înainte de înlocuire.

```powershell
Set-Location 'C:\Users\artio\Desktop\AnalizaAtentiei'
.\start-sources.ps1 -Check
.\start-sources.ps1
```

Verificarea inițializează motorul și interfața fără să pornească surse. Verifică fișierele și disponibilitatea modulelor de bază. Configurația implicită este `configs/orientation_quick.json`, iar launcherul caută și `.venv-completion` în rădăcina proiectului. Pentru alte căi poți folosi `-Python`, `-Model`, `-OrientationConfig` și `-OutputDir`. Lasă `-EngagementModel` nesetat pentru demonstrație. Pentru interfața anterioară folosește `start-desktop.ps1`.

## Conectare din ecranul principal

| Buton | Cum îl folosești |
|---|---|
| Fișiere video | Selectează unul sau mai multe fișiere cu Ctrl. Fiecare fișier se deschide pe un canal. |
| Cameră | Alege indexul camerei, de obicei 0. Calibrarea ghidată începe automat. |
| Fluxuri URL | Introdu o adresă video directă pe rând. Sunt acceptate RTSP(S) și HTTP(S) fără parole, parametri de interogare sau fragmente. Decodarea depinde de OpenCV și de server. |
| Meet · fereastră sau video | Selectează zone individuale dintr-o fereastră sau dintr-o înregistrare. |
| Import JSON | Refolosește o listă autorizată de fișiere, camere și fluxuri în formatul existent. Confirmă lista înainte de pornire. |

Poți combina tipurile de surse în limita a patru canale. De exemplu, deschide două videoclipuri și selectează încă două zone dintr-o fereastră. Un canal oprit ocupă un loc până apeși **Elimină**.

## Meet sau înregistrare cu mai multe persoane

1. Deschide întâlnirea în propria fereastră de browser. Alege o grilă stabilă, fără alte file și fără informații private. Păstrează fereastra vizibilă. Folosește doar imagini pentru care ai permisiune.
2. Apasă **Meet · fereastră sau video**. Alege fereastra și **Previzualizează**. Pentru un fișier folosește **Înregistrare…**. La fișiere, primul cadru trebuie să arate grila dorită.
3. Desenează cu mouse-ul câte un dreptunghi pe participant. Evită numele, chatul și zonele suprapuse. Dimensiunea minimă este 48 × 48 pixeli. Confirmă permisiunea și apasă **Pornește canalele**.
4. Când participantul privește spre un reper cunoscut, apasă **Calibrează** pe canalul său. Dacă nu cunoști direcția de referință, nu interpreta rezultatul ca orientare spre ecran.
5. **Oprește** închide un canal. Captura comună se încheie la oprirea ultimei zone. **Oprește tot** închide toate sursele. Pentru a relua captura ferestrei, elimină canalele oprite și selectează din nou zonele.

Aplicația capturează imaginea întregii ferestre selectate în memorie, fără sunet. Motorul analizează doar zonele alese. Extensia nu se conectează la Google printr-un link și nu accesează fluxurile originale ale participanților. Captura folosește QtMultimedia cu QWindowCapture și backendul FFmpeg. Dacă previzualizarea nu funcționează, folosește o înregistrare autorizată.

**Fiecare canal corespunde unei poziții fixe.** Dacă Meet rearanjează participanții sau începe o partajare de ecran, oprește captura și refă selecția. Aplicația nu recunoaște identități. Schimbarea dimensiunii sau a titlului ferestrei poate întrerupe captura.

## Rezultate și verificare

- **Detalii** deschide istoricul și exportul canalului. **Grilă** revine la vizualizarea comună. Activează **Listă la minimizare** și minimizează aplicația pentru rezumatul compact.
- Motorul existent salvează măsurătorile local în artifacts/ui-runs. Folosește identificatori anonimi și păstrează rezultatele doar cât ai nevoie.
- Orientarea vizuală este o estimare geometrică. Ea nu dovedește atenția sau înțelegerea. Extensia nu include un model de angajament. Fără pachetul respectiv, predicția rămâne indisponibilă.
- Probă recomandată înainte de prezentare. Deschide două fișiere, verifică diferențele dintre imagini, oprește unul și urmărește continuarea celuilalt. Testează apoi separat camera și o fereastră de probă cu două zone, inclusiv după minimizarea aplicației.
- Testele automate din `surse_video/test_channels.py` folosesc date sintetice și detector simulat. Pentru a le rula în mediul proiectului, folosește comenzile de mai jos.
- `surse_video/previzualizare.png` este imaginea ilustrativă inclusă în arhivă.

```powershell
$env:PYTHONPATH = Join-Path $PWD 'src'
.\.venv-completion\Scripts\python.exe -m pytest -q surse_video/test_channels.py
```

## Verificări pe Windows

| Probă | Rezultat |
|---|---|
| `start-sources.ps1 -Check` și pornire normală | Verificarea a trecut. Fereastra principală s-a deschis și s-a închis normal. |
| Două fișiere sintetice | Ambele previzualizări au afișat imagini distincte. După oprirea primului canal, al doilea a ajuns la EOF și a exportat 72 de rânduri. |
| Fereastră Windows sintetică în mișcare | Două zone distincte au transmis cadre. A doua a continuat după oprirea primei și după minimizarea aplicației. Oprirea ultimei zone a eliberat captura comună. |
| Flux HTTP local cu imagini sintetice | Fluxul a afișat cadre, s-a oprit normal și a produs `measurements.csv`. |
| Suite automate relevante | 123 de teste trecute pentru extensie și selecția UI, motor, video și contracte. |

Camera fizică, o întâlnire Google Meet reală și fluxurile RTSP rămân de verificat.
Pentru o repetiție de captură, folosește o fereastră proprie cu conținut care se
actualizează. În această probă, o fereastră complet statică nu a transmis cadre
înainte de expirarea timpului de așteptare. Poți folosi o înregistrare dacă
previzualizarea live nu primește cadre.
