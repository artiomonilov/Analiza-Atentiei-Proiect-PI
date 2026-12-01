# Contractul FeatureEngagementPredictor și starea integrării

`ai/feature_engagement` este al treilea canal ML, separat de:

- `ai/tabular`: Mendeley V3, două etichete și unități incompatibile cu P2.
- `ai/predictor.RealPredictor`: MobileNetV3/GRU, `PreparedSequence` RGB TCHW,
  contract ordinal P1 existent și pachet video propriu.

`FeatureEngagementPredictor` primește un `engine.engagement_features.FeatureWindow`
cu agregatele P2 reale. Nu acceptă `PreparedSequence`, rânduri Mendeley sau o
redenumire arbitrară a yaw/pitch/iris. Nu citește surse și nu creează threaduri,
schedulere sau widgeturi. Nu există fallback la FakePredictor ori formulă
geometrică manuală.

## Intrarea și ieșirea

Intrarea include source_id, run_id, track_id, capture_epoch, window_id,
start_ms/end_ms (10s), preprocessing_version, feature_schema_version,
features numerice/None, sample_count și statusul de calitate. Schema exactă
este `p2-engagement-window-v1`; [metoda celor 33 features](daisee-p2-feature-experiment.md).
Nu poate combina contexte diferite, calibrări individuale sau trackuri schimbate.

Ieșirea păstrează contextul complet și adaugă:

| Câmp | Semnificație |
|---|---|
| status/reason | OK, MODEL_UNAVAILABLE, INCOMPATIBLE_INPUT, insuficiență/no-face/track schimbat, LIVE_DISABLED sau ERROR |
| levels | `{engagement: 0..3}` numai la OK; altfel None |
| class_probabilities_daisee | Probabilități pentru nivelurile 0,1,2,3; None la indisponibilitate |
| model_version | Versiunea și identificatorul modelului, fără confundare cu pachetul Mendeley |
| feature_schema_version/preprocessing_version | Schema și implementarea P2 cerute |
| face_coverage | Suportul eșantioanelor faciale în fereastra analizată |
| calibration | Declarație explicită privind calibrarea probabilităților |
| validated_for_attention | False, fix |
| interpretation | Clasificare de comportament vizual conform etichetelor engagement DAiSEE |

Pachetul verifică hashuri, clase 0–3, ordinea trăsăturilor, spliturile pe
participanți, versiunile bibliotecilor și dovezile declarate de antrenare reală.
`inspect_package` nu deserializează. Încărcarea joblib cere `trusted_local=True`;
nu încărca pachete din surse necunoscute, deoarece hashul nu autentifică autorul.
Pachetele sintetice de test sunt refuzate implicit. Testele pot opta explicit
pentru ele, fără a le transforma în dovezi experimentale sau modele live.
Ieșirea marchează `training_data_kind` și `is_software_test`. Dacă toate
măsurătorile din subsetul modelului lipsesc, rezultatul este INSUFFICIENT_DATA,
chiar când alte canale, nefolosite de acel model, ar fi disponibile.

## Starea P2/P3

Inferența nu cere targetul sau participant_id. Pentru o fereastră produsă de
P2FeatureStream, salvează `window.to_dict()` ca JSON și rulează offline:

```powershell
python -m audience_analysis.ai.feature_engagement predict-window artifacts/daisee/engagement-model-v1 window.json --trusted-local --out prediction.json
```

Comanda `predict ... features.csv --clip-id ...` este o comoditate pentru
datasetul de evaluare; `predict-window` și API-ul Python funcționează fără
etichete. Trackul streamului de extracție este local ferestrei și nu reprezintă
identitate persistentă. În integrarea viitoare trebuie corelat cu trackul P2
și window_id, fără presupunerea că același număr local identifică aceeași persoană.

**Inferența live și UI rămân dezactivate.** Nu s-au modificat `RealPredictor`,
protocolul `Predictor`, semnalele controllerului sau widgeturile pentru a
substitui modele. Nu există o opțiune nouă care să activeze automat acest model
la import ori la pornirea REAL/demo. `predict(..., live=True)` întoarce
`LIVE_DISABLED` inclusiv pentru un pachet încărcat corect.

Modelul real selectat este eyes__logistic, versiune
`daisee-p2-1.0.0-2fc9d5e61d0d`: test accuracy 34,49%, macro-F1 0,2165,
balanced accuracy 0,2440, MAE 0,9282. Dummy are accuracy 49,83%, balanced
accuracy 0,25 și MAE 0,5035. Aceste rezultate și fragilitatea la dropout
nu susțin acceptarea în producție. Nu promovăm alt candidat după citirea testului.

Adaptorul pregătit are două componente:

1. `P2FeatureStream` procesează cadre deja capturate, cu resampling înainte de
   MediaPipe și reset al stării per fereastră. Aceeași clasă se folosește la
   dataset și trebuie folosită pentru inferența viitoare. Fereastra P2 existentă
   de orientare vizuală nu este un înlocuitor pentru aceste caracteristici.
2. `EngagementResultGate` validează source/run/track/epoch și sfârșitul ferestrei;
   invalidate la Stop și activate cu run nou la Restart resping răspunsurile
   vechi și duplicate. Nu este un scheduler sau worker nou.

`engine.engagement_export.export_predictions` scrie opțional un sidecar cu
contextul ferestrei, nivelul/probabilitățile, versiunea, schema și acoperirea.
Valorile absente rămân celule goale. Nu introduce targeturi de clip în
`measurements.csv` și nu modifică exportul geometric per cadru.

Pentru activarea ulterioară sunt necesare o decizie explicită pe rezultatele
evaluate, criterii de acceptare pe clase și missingness, verificarea variantei
P2 reale la cadența/versionarea antrenării și evaluare pe sesiuni locale
autorizate. Calculul modelului trebuie rutat prin lucrătorul AI P2 existent,
fără scheduler în UI și fără o a doua captură sau dublare a geometriei.

P3 va afișa ulterior „Nivel de engagement estimat conform DAiSEE”, versiunea,
fereastra, acoperirea și indisponibilitatea. Nu va afișa un procent de atenție
sau certitudine cognitivă. Nu se folosește pentru notare, sancțiuni sau
monitorizare ascunsă. Testele software nu substituie această acceptare.

## Verificări

Testele noi acoperă etichete/manifest AVI–MP4, lipsă de leakage, schema,
agregarea circulară, missingness, separarea contextelor/calibrărilor,
eșantionare înainte de geometrie, imputarea train-only, antrenare/evaluare
sintetică explicită, packaging/trust/checksums, predictor, Stop/Restart și CSV.
Suita integrată existentă verifică separat UI REAL/demo fără activarea modelului.
Rezultatele efectiv rulate sunt consemnate în raportul experimentului.
