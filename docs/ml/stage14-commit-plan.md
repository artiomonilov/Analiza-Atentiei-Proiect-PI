# Etapa 14 — două grupuri pentru revizuire și commit local

Branch: `codex/video-engagement-ml`. Bază verificată:
`a1baaeca92aa83715b806a1a5e013d7d634ea161`.

**Commiturile nu sunt încă create.** Utilizatorul a cerut revizuirea listei și
a diferențelor staged, apoi aprobare înaintea celor două commituri locale.
Nu este necesară o aprobare pentru antrenare: nu se execută antrenare aici.
Nu se execută push sau merge și nu se modifică branchurile colegilor.

## A — implementare, configurații și teste: 17 fișiere

Titlu propus: `Preserve Stage13 ROI experiments and add read-only Stage14 audit`

```text
.gitattributes
configs/stage13-training.json
scripts/audit_stage14.py
scripts/finalize_stage13.ps1
scripts/package_stage13.py
scripts/report_stage13.py
scripts/run_stage13.ps1
scripts/stage13_inspect.py
scripts/verify_stage13.py
src/audience_analysis/ai/roi_model.py
src/audience_analysis/ai/stage13_training.py
src/audience_analysis/video/face_roi.py
src/audience_analysis/video/stage13_cache.py
tests/ai/test_roi_model.py
tests/ai/test_stage13_training.py
tests/video/test_face_roi.py
tests/video/test_stage14_audit.py
```

14 fișiere sunt implementarea/configurația/testele Stage13 inițiale,
conservate byte cu byte și verificate cu bundle-ul anterior. Trei sunt noi:
regulile EOL care păstrează hashurile, utilitarul de audit fără fit/inferență
și șase teste de integritate a auditului. Contractele comune, schedulerul,
RealPredictor și UI nu sunt modificate.

Scripturile Stage13 sunt păstrate pentru reproducerea istorică. Unele
antrenează/refac modele, iar `stage13_inspect.py` produce QA local cu imagini;
**nu au fost executate în Etapa 14**. Ele cer date și artefacte externe și
calea locală DAiSEE deja documentată. Nu sunt hookuri sau pași automați ai
aplicației. Împachetarea Stage13 necesită și raportul din grupul B; două
commituri formează consolidarea completă.

## B — rapoarte și documentație: 5 fișiere

Titlu propus: `Document DAiSEE label quality and research decision`

```text
README.md
docs/ml/daisee-stage13-finetuning.md
docs/ml/stage14-commit-plan.md
docs/ml/stage14-data-quality-audit.md
docs/ml/stage14-research-decision.md
```

Raportul Stage13 este conservat, nu regenerat. Cele două rapoarte Stage14
documentează distribuțiile, disponibilitatea, biasul, etichetele, evaluarea și
decizia A/B/C. README corectează afirmațiile despre absența modelelor evaluate
offline, distinge inventarul arhitectural istoric și arată rezultate deja
verificate. Nu anunță un model acceptat sau disponibil în UI.

## Rămân excluse din ambele commituri

| Categorie | Căi locale / exemple |
|---|---|
| Date brute externe | `C:\Users\artio\Downloads\DAiSEE.zip`, arhiva Mendeley, checkpointul original din Downloads |
| Ponderi și modele | `artifacts/pretrained/`, modelele tabulare/geometrice, `artifacts/stage12/mean-models-v1/`, `artifacts/stage13/models-v1/`, checkpointuri B pe epoci |
| Cache / date derivate | `artifacts/daisee/`, `artifacts/stage12/visual-*-v1/`, `artifacts/stage13/roi-*-v1/`, NPZ și CSV reale |
| Imagini / QA / clipuri | `artifacts/stage13/local-qa/`, probe AVI și orice crop/cadru de participant |
| Rezultate audit detaliate | `artifacts/stage14/audit-final/`, inclusiv liste de excluderi și CSV per participant/clasă; rulările intermediare sunt păstrate |
| Conservare / distribuție locală | snapshoturi, bundle-uri ZIP, hashuri, loguri și rapoarte generate în `artifacts/` |
| Medii / build / exporturi | `.venv-stage12/`, cache-uri Python/pytest, egg-info, `build/`, `exports/`, `results/` |

Detectorul YuNet și exemplul manifest CSV sunt deja urmărite în HEAD, au
roluri explicite și nu se adaugă din nou sau șterg. `.gitignore` rămâne
neschimbat; nu se folosește `git add .` sau `--force` pentru date ignorate.

## Dovezile revizuirii

Fișierele de mai sus sunt introduse în index prin căi explicite, cu verificarea
egalității dintre lista staged și reuniunea A+B. Diferențele sunt păstrate
local în `artifacts/stage14/review/group-A.patch` și `group-B.patch`; manifestul
de review include pentru fiecare cale blob-ul din index, hashul working tree
și dimensiunea. `git diff --cached --check` verifică whitespace-ul. Se verifică
separat lipsa fișierelor binare/date noi și existența linkurilor locale din
documentația nouă. Un checkout din index verifică bytes și ID-ul preprocesării
fără a porni experimentul.

Snapshotul Git din auditul de date a fost făcut înainte de staging. Starea
finală staged și patchurile sunt în `artifacts/stage14/review/`; niciunul
nu este introdus în Git. Testele noi de audit sunt executate separat, fără
suitele care optimizează modele și fără testele istorice din rădăcina tests.

După aprobarea explicită, se creează întâi commitul A cu numai căile A;
se reverifică indexul rămas și se creează B cu numai căile B. Orice modificare
ulterioară a acestor fișiere necesită actualizarea review-ului înainte de
commit. Nu se includ automat alte schimbări sosite între timp.
