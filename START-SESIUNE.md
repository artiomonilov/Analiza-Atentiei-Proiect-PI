# Orientarea vizuală pe durata sesiunii

`start-session.ps1` pornește extensia de sesiune cu motorul existent și configurația `configs/orientation_quick.json`. `start-sources.ps1` rămâne disponibil pentru interfața anterioară. Directorul `demo-sesiune` include lista JSON și ignoră fișierele media locale. Exporturile implicite sunt în `artifacts/ui-runs`, ignorat de Git.

```powershell
Set-Location 'C:\Users\artio\Desktop\AnalizaAtentiei'
.\start-session.ps1 -Check
.\start-session.ps1
```

Verificarea testează inițializarea și caută fișierele de model. Pentru locații diferite folosește -Python, -Model, -OutputDir sau -OrientationConfig. Lansarea nu activează automat un model de angajament.

## Test rapid cu patru fișiere

Alege **Fișiere video**, selectează patru clipuri cu Ctrl și apasă **Calibrează toate** când pozițiile de referință sunt potrivite. Poți și recalibra separat fiecare canal. În lipsa unei direcții cunoscute, rezultatul indică doar apropierea de poziția pe care ai ales-o.

Pentru un set repetabil, pune patru fișiere MP4 autorizate în demo-sesiune cu numele din tabel, apoi alege **Import JSON** și deschide demo-sesiune/patru.json. Poți folosi și propriile clipuri DAiSEE, cu extensiile corecte în JSON. Fișierele media nu sunt incluse. Mai jos sunt pagini Pexels pentru testarea redării, fără etichete de atenție. Verifică [condițiile de utilizare](https://www.pexels.com/terms-of-service/) pentru utilizarea dorită.

| Nume | Clip | Durată |
|---|---|---|
| 01.mp4 | [Apel video la laptop](https://www.pexels.com/video/man-in-front-of-a-laptop-4052826/) | 28 s |
| 02.mp4 | [Luarea notițelor](https://www.pexels.com/video/young-man-writing-notes-while-on-a-video-call-7585042/) | 28 s |
| 03.mp4 | [Conversație la birou](https://www.pexels.com/video/a-woman-talking-in-front-of-a-laptop-9198467/) | 42 s |
| 04.mp4 | [Apel seara](https://www.pexels.com/video/a-woman-talking-on-a-video-call-using-a-laptop-6586300/) | 14 s |

La finalul celui mai scurt clip, statisticile sale trebuie să rămână vizibile, iar celelalte trei canale să continue. Verifică și **Listă la minimizare**. Scorul recent devine indisponibil după oprire.

## Google Meet și înregistrări cu grilă

1. Folosește o întâlnire de probă cu acord pentru analiză. Deschide-o într-o fereastră separată, fixează participanții în Meet și păstrează fereastra vizibilă. Oprește notificările și evită chatul sau numele în zonele alese.
2. În aplicație alege **Meet · fereastră sau video**, apoi fereastra din listă și **Previzualizează**. Pentru un fișier alege **Înregistrare…**. Fereastra este previzualizată integral în memorie.
3. Desenează dreptunghiuri separate pentru participanți. Pentru o grilă cu patru zone egale poți desena un singur dreptunghi exterior și apăsa **Împarte în 2 × 2**. Verifică delimitarea fiecărei zone. Ai nevoie de patru locuri libere pentru acest buton.
4. Confirmă permisiunea pentru analiză. Doar dacă ai acord separat pentru înregistrare, bifează opțiunea de salvare AVI. Implicit nu se înregistrează. Nu te baza pe o notificare automată în Google Meet pentru captura locală.
5. Apasă **Pornește canalele**. Roagă participanții să privească centrul ecranului și apasă **Calibrează toate**. Dacă nu poți stabili reperul pentru un canal, lasă rezultatul lipsă.
6. Oprește captura dacă se schimbă participanții, se rearanjează ferestrele sau începe o prezentare. Elimină canalele și selectează din nou zonele. Se urmăresc poziții fixe în imagine. Identitatea participanților nu este verificată. O schimbare a titlului sau rezoluției ferestrei poate închide captura.
7. **Oprește** încheie un singur canal. **Oprește tot** încheie toate canalele. Așteaptă finalizarea fișierelor înainte de a le deschide. La o nouă pornire ai o nouă rulare.

După primul cadru, o fereastră statică poate aștepta cadre noi. Un cadru vechi nu este retrimis ca o măsurătoare nouă. O sursă care continuă să livreze repetat aceeași imagine nu poate fi distinsă cu certitudine de o persoană nemișcată. Captura necesită QtMultimedia și backendul FFmpeg. Este o captură locală de pixeli, fără integrare cu contul Google sau cu fluxurile interne ale apelului.

## Interpretarea statisticii

- **Recent** este indicele din fereastra mobilă a modelului. Configurația rapidă folosește 5 secunde.
- **Aliniat** este procentul de timp valid cu aliniere vizuală de minimum 70/100. Pragul este o alegere experimentală. Se folosesc scorurile pe cadru din geometria existentă, cu 60% orientare a capului și 40% poziție relativă a irisurilor. Între observații valide consecutive se interpolează liniar.
- **Acoperire** este timpul valid împărțit la durata de la pornirea canalului. Pentru fișiere se folosește timpul media până la ultimul cadru, iar pentru live durata rulării. Aplicația nu poate include perioada anterioară pornirii capturii.
- Se exclud calibrarea, lipsa feței sau a irisurilor, intervalele dintre repere diferite și golurile peste limita din configurație, implicit 500 ms. Procentul se afișează după cel puțin 2 secunde valide și suficiente observații în configurația rapidă. Recalibrarea în aceeași rulare păstrează statisticile anterioare.
- Exemplu de 60 s cu 40 s aliniate, 10 s în afara reperului și 10 s fără date. Rezultatul este 80% aliniere din 50 s valide și 83,3% acoperire. Privirea în jos la notițe nu dovedește lipsa atenției. Nu folosi acest indicator pentru evaluarea studenților.

## Fișiere și limite

**Exportă sesiunea CSV** face o fotografie a tuturor rulărilor din aplicația curentă, inclusiv ale canalelor eliminate. Fiecare pereche source_id și run_id are propriul rând. Un procent lipsă rămâne gol în CSV. Duratele sunt în secunde.

La încheiere, directorul implicit este `artifacts/ui-runs/<canal>/<run_id>/`. Pe lângă exporturile existente se adaugă următoarele fișiere.

- `orientare_sesiune.csv` conține rezumatul canalului.
- `zona.avi` este salvat doar la cerere din dialogul Meet, pentru zone live sau dintr-o înregistrare. Conține decupajul procesat, fără sunet, MJPG la 10 FPS. AVI poate ocupa mult spațiu. Rezultatul reflectă calitatea imaginii din fereastră.
- `timp_video.csv` mapează cadrele AVI la timpii originali și marchează repetările pentru redare. Pauzele peste 0,5 s sunt comprimate în AVI. Statisticile provin din observațiile originale. Nu recalcula timpul din durata AVI.

Pentru a rula testele cu date sintetice din PowerShell, folosește mediul local.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONPATH = Join-Path $PWD 'src'
.\.venv-completion\Scripts\python.exe -m pytest -q sesiune_video
```

## Verificări pe Windows

- `start-session.ps1 -Check` a trecut. Launcherul normal a deschis fereastra și a returnat codul `0` la închidere. Selecția de teste pentru cele două extensii, UI, motor, video și contracte a trecut cu 147 de teste.
- Patru clipuri sintetice au avut previzualizări și rulări distincte. După EOF la primul clip, celelalte trei au continuat. Rezumatul a rămas vizibil după minimizare, iar CSV-ul comun a inclus și canalul eliminat.
- Într-o fereastră sintetică cu imagine în mișcare, două zone au produs AVI-uri cu 16 și 28 de cadre, deschise la verificare. Oprirea primei zone a lăsat a doua zonă activă, inclusiv după minimizarea aplicației. Numărul cadrelor corespunde cu `timp_video.csv`. Un test separat verifică marcarea cadrelor repetate și comprimarea pauzelor lungi. Rularea cu patru clipuri a confirmat că înregistrarea implicită este oprită.
- Probele de captură au folosit imagini sintetice. Acceptarea pe o cameră fizică sau într-un apel Google Meet real cu acord rămâne de făcut.

[Fixarea participanților în Meet](https://support.google.com/meet/answer/7501121) · [Aspectul grilei](https://support.google.com/meet/answer/9292748) · [Notele Google privind Media API](https://developers.google.com/workspace/meet/release-notes)
