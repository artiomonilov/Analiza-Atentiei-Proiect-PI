# Orientare vizuală pe durata lecției

Extensia `lectie_video` folosește interfața și motorul de sesiune din `orientare-ui`. Launcherul `start-lesson.ps1` folosește mediul local al proiectului, inclusiv `.venv-completion`. Pentru interfața de sesiune poți porni `start-session.ps1`.

```powershell
Set-Location 'C:\Users\artio\Desktop\AnalizaAtentiei'
.\start-lesson.ps1 -Check
.\start-lesson.ps1
```

## În timpul cursului

1. Adaugă sursele autorizate și calibrează-le. Pentru Meet, menține grila fixă. Poți face pregătirea înaintea orei. Pentru un demo cu fișiere scurte, pornește întâi lecția și adaugă apoi fișierele, deoarece redarea începe la deschidere.
2. Apasă **Începe lecția** când începe ora. Cronometrul este comun. Nu există legătură cu ora oficială din Google Meet și nici recuperare a timpului de dinainte de apăsarea butonului.
3. Citește procentul cumulat din grilă sau bifează **Listă la minimizare**. **Recent** rămâne scorul mobil al rulării și poate reflecta câteva secunde de dinainte de începerea lecției.
4. Deschide **Istoric pe minute**, selectează ID-ul anonim și urmărește totalul, graficul și tabelul. Ultima bară folosește numai partea scursă din minut. Culorile indică orientarea spre reper, orientarea în afara lui și lipsa datelor. Poți lăsa fereastra deschisă.
5. **Exportă lecția CSV** salvează starea curentă a tuturor participanților, inclusiv a celor eliminați. **CSV pe rulări** păstrează calculul vechi, raportat la timpul valid al fiecărui canal.
6. **Încheie lecția** fixează durata, oprește toate sursele și înregistrările, deschide raportul și salvează fișierul CSV în `artifacts/ui-runs/lectii/`. Dacă ai folosit -OutputDir, caută subfolderul lectii acolo. Închiderea normală a aplicației în timpul unei lecții declanșează și ea salvarea. **Lecție nouă** reia timpul de la zero.

## Cum citești procentele

Exemplu cu o lecție și o rulare de 60 de secunde, dintre care 40 spre reper, 10 în afara lui și 10 fără date.

| Indicator | Calcul | Exemplu |
|---|---|---|
| **Acoperire** | Timp valid / timp total al intervalului | 50 / 60 = **83,3%** |
| **Aliniat** în **CSV pe rulări** | Timp spre reper / timp valid al rulării | 40 / 50 = **80%** |
| **Spre reper** în raportul lecției | Timp spre reper / timp total al lecției sau minutului | 40 / 60 = **66,7%** |

Un scor geometric de cel puțin 70/100 contează ca timp spre reper. Lipsa feței, a irisurilor sau a unui reper valid reduce acoperirea. Privitul în jos pentru a lua notițe poate reduce alinierea chiar dacă urmărești lecția.

Se păstrează pragul experimental de 70/100 din sesiune_video. Se folosește scorul geometric brut al fiecărui cadru, cu interpolare liniară între observații valide consecutive ce au același reper și aceeași țintă. Un interval care trece peste limita dintre minute se împarte la acea limită. Se măsoară timpul real de procesare comun, inclusiv pentru fișiere, cu ceas monoton. Întârzierile de procesare pot deplasa ușor momentele din istoric față de fișierul sursă.

- Perioadele fără flux, calibrarea, datele invalide și golurile care depășesc limita din configurație (implicit 500 ms în timpul sursei sau al lecției) intră la **Fără date**.
- Procentul rămâne gol în CSV și apare ca o liniuță în interfață când nu există suficiente date valide. Cu configurația rapidă sunt necesare minimum 2 secunde valide și 10 observații. Această verificare se aplică separat fiecărui minut și totalului.
- **Oprește tot** și sfârșitul unui fișier nu încheie lecția. Durata continuă să crească, inclusiv pentru canalele oprite. Repornirea aceleiași surse pe același card păstrează totalul. Eliminarea și readăugarea creează o intrare distinctă, de exemplu S01.2. Schimbarea persoanei într-o zonă fixă nu este detectată automat.
- Raportul include câte un rând total și câte un rând pentru fiecare minut al fiecărui participant. Coloana aligned_pct_of_period folosește întregul interval. valid_pct indică acoperirea. Duratele sunt în secunde. Liniile total și minute nu trebuie însumate între ele.
- Orientarea vizuală nu stabilește atenția cognitivă sau înțelegerea. Folosește date autorizate și nu evalua studenții prin acest procent. Salvarea video rămâne opțională și separată de CSV.

## Verificare locală

În mediul proiectului, cu pytest și pytest-qt instalate, rulează din PowerShell în rădăcina proiectului.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONPATH = (Join-Path $PWD 'src')
.\.venv-completion\Scripts\python.exe -m pytest -q lectie_video sesiune_video tests/ui/test_guided_studio.py
```

Pe Windows, verificarea launcherului și pornirea normală au trecut. Au trecut 157 de teste din selecția pentru extensiile video, UI, motor și contracte. Într-o probă nativă cu două videoclipuri sintetice, al doilea a intrat după pornirea lecției și a continuat după oprirea primului. Istoricul și CSV-ul final au păstrat ambele intrări cu aceeași durată de lecție. Testul de calcul verifică separat valorile 83,3%, 80% și 66,7% din exemplu.

O probă cu o cameră fizică sau cu o întâlnire reală autorizată rămâne de făcut.
