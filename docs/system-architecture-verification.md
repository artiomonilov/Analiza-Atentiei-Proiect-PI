# Verificarea documentației arhitecturale

Data: **24 noiembrie 2026**. Worktree: `AnalizaAtentiei-ui-integration`. Branch verificat: `integration/artiom-ilie-ema-ui`. Scop: documentație, fără schimbarea funcționalităților, branch-ului, fără merge, commit sau push.

## Livrabile

- [README](../README.md#arhitectura-generală-a-aplicației): introducere, schemă Mermaid completă, tabel de module, traseu video, tehnologii, entry points, documentație detaliată și limite. Secțiunile existente sunt păstrate; câteva formulări istorice au fost delimitate/corectate ca să nu contrazică integrarea REAL.
- [system-architecture.md](system-architecture.md): 17 secțiuni, arhitectură și apeluri confirmate din cod, trei diagrame incluse, fluxurile alternative și legacy, contracte, fișiere de export, lifecycle, calibrare/validare, limite și extensii.
- [system-module-inventory.md](system-module-inventory.md): 72 fișiere Python (65 pachet + 7 scripturi root), 3 launchere PowerShell și 188 relații de import interne. Pentru fiecare modul: rol, I/O, apelare/stare, simboluri cu linii, dependențe și consumatori.
- Surse editabile: [sistem](diagrams/system-architecture.mmd), [traseu video](diagrams/video-data-flow.mmd), [experiment](diagrams/experimental-validation.mmd).

## Inspecție arhitecturală

Au fost analizate recursiv fișierele Python prin AST, apoi citite implementările fluxurilor: compoziție desktop și CLI, controller/workers/scheduler/stores, surse/tracking/preprocesare, MediaPipe/head/eyes/temporal, estimator vizual, încărcare pachet P1 și HF, calibrare/validation/freeze, dashboard/sesiuni, exporturi și intrări legacy. Au fost inspectate pyproject, configurațiile JSON, launcherele PowerShell, structura testelor și documentația existentă.

Muchiile majore sunt confirmate din apeluri reale: desktop → controller; controller → SourceWorker; SourceWorker → reader/YuNet/tracking/geometrie/builder; FacialAnalysisSession → un apel MediaPipe per cadru → head/eyes → temporal și orientare; scheduler → InferenceWorker → RealPredictor; rezultate/stores → UI; writers → CSV/JSON; dashboard → SessionStore/validation; freeze → guards model/cod/mediu/proveniență. Inventarul de importuri nu este prezentat ca traseu runtime obligatoriu pentru toate modurile.

## Verificări de execuție

Interpretor: `..\.venv-completion\Scripts\python.exe`, CPython **3.13.2**, cu `PYTHONPATH` fixat la `src` al worktree-ului. Nu s-au instalat pachete.

**12 verificări CLI reușite**, cod de ieșire 0 și text `usage:`: lansarea `python -m audience_analysis` fără mod, apoi `--help` pentru modulul principal, `engine.cli`, `ai.cli`, `experiment`, `run_video_analysis.py`, `calibrate_session.py`, `experimental_session.py`, `run_validation.py`, `run_dashboard.py`, `test_face_landmarker.py`, `compare_blinks.py`. Ajutorul nu validează inferența pe date reale.

**Importuri native reușite:** NumPy, cv2, MediaPipe, torch, torchvision, transformers, PIL și `PySide6.QtCharts.QChart`. Citirea metadatelor a identificat scikit-learn și PyQt5 ca absente în mediul inspectat; nu sunt necesare geometriei REAL. Matplotlib este disponibil, dar opțiunea sa de raportare nu are extra declarat în pyproject. Versiunile sunt consemnate în [tabelul dependențelor](system-architecture.md#3-external-dependencies).

### Pytest

Prima încercare a selecției implicite, cu basetemp în TEMP-ul sandboxului: **207 passed, 142 errors, 36.56 s**. Erorile au fost la setup: pytest nu a putut crea directoare temporare numerotate (`OSError: could not create numbered dir ... after 10 tries`). Acesta nu a fost raportat ca succes al suitei și nu s-a modificat codul pentru a-l ascunde.

Reluarea folosește un director nou ignorat în `artifacts/`, conform soluției documentate deja în [environment.md](environment.md). Include explicit `tests` (deci și fișierele istorice), cu markerii care execută antrenare sau creează checkpointuri excluși:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
$architectureTemp = Join-Path (Get-Location) ('artifacts\architecture-check-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $architectureTemp | Out-Null
$env:TEMP = $architectureTemp
$env:TMP = $architectureTemp
..\.venv-completion\Scripts\python.exe -m pytest tests -q -p no:cacheprovider -m "not training and not checkpoint_fixture" --basetemp (Join-Path $architectureTemp 'pytest')
```

**Rezultat verificat al reluării: 366 passed, 3 deselected în 100.79 s; exit code 0.** Sunt incluse și testele istorice din `tests/test_*.py`, cu excluderile de markeri precizate în comandă. Rezultatul nu este preluat dintr-un raport anterior. Nu au rămas erori în această reluare.

Nu au fost descărcate modele/date, nu s-a antrenat un model și nu s-au colectat sesiuni reale. Testele de integrare cu fixtures/mocks și Qt offscreen nu sunt validare experimentală pe persoane sau acceptare vizuală manuală a interfeței.

## Verificări statice și Mermaid

- 75 de căi din inventar confirmate ca fișiere existente.
- 692 de linkuri Markdown locale verificate, inclusiv ancore și referințe la liniile simbolurilor; zero linkuri locale lipsă în README și cele trei documente arhitecturale.
- Blocuri de cod închise, trei surse `.mmd` și patru copii Mermaid incluse în Markdown concordante cu sursele (una în README, trei în documentul detaliat).
- Diagrama principală: 34 noduri și 7 subgraphs; traseul video: 33 noduri; fluxul experimental: 12 noduri. Referințele nodurilor și închiderea subgraphurilor sunt verificate static; nu există ținte de muchii nedefinite.
- `git diff --check -- README.md` fără erori; inspecție suplimentară de whitespace pentru documentele noi.

Nu există `mmdc` în PATH și nici pachetele Node `mermaid` / `@mermaid-js/mermaid-cli` rezolvabile local din worktree. Nu s-au instalat renderere și nu s-au trimis diagramele către servicii externe. S-au verificat sintaxa utilizată, blocurile/subgraphurile, definițiile/referințele nodurilor și concordanța copiilor Mermaid. **Randarea și lizibilitatea finală pe GitHub nu sunt verificate automat**; rămâne verificarea vizuală în preview-ul Markdown/GitHub. Nu este furnizat SVG neverificat.

## Limite și verificări manuale rămase

- GitHub trebuie să afișeze diagrama după publicarea documentației; acest task nu publică modificările.
- Componentele locale de integrare erau deja modificate/necomise la început; inventarul descrie acel cod, fără a-l atribui automat unor persoane sau a susține că există pe remote.
- Modelul real de angajament evaluat nu este livrat. MODEL_UNAVAILABLE și N/A sunt descrise explicit; FakePredictor este numai DEMO.
- Desktopul este D01, iar fluxul C/D/V este dedicat CLI/dashboard. Scorul vizual per run nu are transfer de referință/freeze C→V și nu este predicție validată de atenție.
- Validitatea științifică a parametrilor, consimțământul, independența înregistrărilor, calitatea adnotărilor și precizia geometrică necesită experimente autorizate și referințe potrivite.

## Git și domeniul modificărilor

Branch-ul a rămas `integration/artiom-ilie-ema-ui`, HEAD `c69808ed7fb71a9972ff1a104f1b6a250301c4cb`. Fingerprinturile SHA256 înainte/după documentare pentru **107 fișiere de implementare, teste, scripturi și pyproject** sunt identice. Modificările locale de integrare preexistente sunt păstrate. README era deja modificat la început, iar acest task îi adaugă documentația; noile căi Git sunt numai cele șase fișiere din `docs/` enumerate mai jos. Nu s-au făcut operații Git de mutare/publicare.

Fișiere noi ale acestui task: cele trei documente `system-architecture.md`, `system-module-inventory.md`, `system-architecture-verification.md` și cele trei surse `.mmd` din `docs/diagrams/`. Singurul fișier preexistent editat pentru acest task este README. Nu s-au modificat funcționalități sau contracte. Fișierele temporare de teste din `artifacts/` sunt generate/ignorate, nu livrabile sau date experimentale reale.
