# Compatibilitatea V3 cu P1/P2/P3

Audit: 1 decembrie 2026. Integrarea UI rămâne dezactivată. Nu s-au schimbat
`contracts.py`, `config.py`, schedulerul, preprocesarea video sau `RealPredictor`.
Fișierele acestora aveau deja modificări locale înaintea acestui task.

## Arhitectura inspectată

P1 primește `PreparedSequence` float32 RGB `[T,3,H,W]` și întoarce
`ModelOutput.levels` ordinal 0–3. `RealPredictor` încarcă pachetul video separat,
MobileNetV3/GRU. P2 deține captura, asocierea pe track, preprocesarea secvenței și
lucrătorul P1. Geometria MediaPipe este calculată de `engine/facial.py`, folosind
aceleași cadre capturate; rezultatul `FacialFeatureResult` verifică identitatea
source/run/frame/time/epoch/track. P3 primește motorul și afișează rezultatele.

`FacialCSVExport` scrie câmpurile `VideoMeasurement` plus source_id, run_id,
track_id, capture_epoch, association_status. `measurements.csv` nu conține
toate casetele YuNet, rezoluția cadrului, irisul în coordonate de imagine,
landmarkurile complete, numărul de fețe sau scorurile detectorului.

Clasificatorul nou are intrări tabulare și două clase. Nu implementează fals
protocolul `Predictor.predict(PreparedSequence)`. `TabularPredictor` și adaptorul
`predict_p2` sunt offline, în P1; nu citesc surse video, nu creează cozi sau UI.
Adaptorul nu este conectat la niciun worker. Un viitor calcul ML trebuie plasat
prin mecanismul P2 existent, fără un al doilea scheduler în UI.

## Matrice de corespondență (toate cele 37 de coloane)

Stări: **candidat** = aceeași idee, echivalență nevalidată; **incompatibil** =
intrarea exportată are altă semantică/reper; **absent** = lipsește din export;
**adaptor** = există date intermediare, dar conversia și acordul necesită validare.
Niciun subset complet nu are în prezent echivalență demonstrată cu V3.

| Caracteristici V3 | Date efective în aplicație | Stare și corecția necesară |
|---|---|---|
| face_present | face_detected boolean MediaPipe, disponibil și numeric 0/1 | Candidat. Validare pe cadre pereche, inclusiv ocluzii/multiple fețe. V3 inițial folosea BlazeFace; prezența MediaPipe și casetele YuNet pot diferi. Nu copia automat. |
| no_of_face | Numai face_detected în measurements; `FramePacket.face_boxes` are toate casetele YuNet, MediaPipe este configurat cu num_faces=1 | Absent din CSV; adaptor din același FramePacket, cu definiție de detector/prag și cazuri multiple validate. Nu deduce numărul din boolean. |
| face_x, face_y, face_w, face_h | Casete YuNet în pixeli, în FramePacket, nu în measurements | Adaptor. Detector, rotunjire, margini, rezoluție și persoana asociată trebuie păstrate. Nu presupune aceleași bbox ca V3. |
| face_conf | Export absent; YuNet nu expune scor în FaceDetection | Absent. V3 0–99,2304, scară aparent procentuală; nu echivala cu 0–1 fără documentație și test. |
| left_eye_x/y, right_eye_x/y, nose_tip_x/y, mouth_x/y | Landmarks MediaPipe normalizate în memoria aceluiași cadru, nu în measurements | Adaptor. Identifică indicii anatomici, left/right subiect vs imagine, centru vs colț, rezoluția și oglindirea V3. Înmulțirea cu dimensiunea imaginii singură nu demonstrează echivalența. |
| head_pitch, head_yaw, head_roll | pitch/yaw/roll în grade | Incompatibil/nevalidat. V3: pitch [−0,056530674;0,073983335], yaw [−0,076724236;0,061818776], roll [−0,004108389;0,001914601]. Nu presupune radiani, grade sau scalare MaxAbs. |
| head_pose | Nu există categorie forward/left/right/down în measurements | Absent. Necesită definiția categoriilor și pragurilor V3, apoi verificare; nu utiliza pragurile V1 automat. |
| pupil_left_x/y, pupil_right_x/y | left_iris_x/y, right_iris_x/y normalizate în reperul local al ochiului | Incompatibil. V3 pupil x ajunge la 1155/1221 și y la 598/578, aparent pixeli globali. Sunt necesare coordonatele de imagine ale irisului, definiția pupil vs iris, rezoluția, originea, axele și left/right. |
| gaze_on_screen | Fără clasificator de privire pe ecran; doar iris/gaze_delta | Absent. Necesită calibrare ecran/cameră și definiția V3. Nici EAR, nici iris_x=0,5 nu demonstrează privirea pe ecran. |
| gaze_direction | Fără categorii V3 | Absent. `None`, center și patru diagonale au nevoie de reguli și calibrare documentate. |
| gazePoint_x, gazePoint_y | Fără punct al privirii pe ecran | Absent. Nu sunt coordonate de iris sau poziția capului. Necesită model/calibrare și reperul original. |
| hand_count, left_hand_x/y, right_hand_x/y, hand_obj_interaction | Nu există detector mâini în această cale P2 | Absent. Necesită detector și definiții pentru coordonate/interacțiuni. Nu completa cu zero. |
| phone_present, phone_loc_x/y, phone_conf | Nu există detector telefon în această cale P2 | Absent. Necesită model separat și praguri/casete/convenții validate; nu completa cu zero. |

## Repere numerice verificate în cod și într-un export real

`head_pose.py`: sistem drept, vectori coloană, +X dreapta imaginii, +Y sus,
+Z spre observator; rotații active `Rz(roll) @ Ry(yaw) @ Rx(pitch)`, pozitive
după regula mâinii drepte. Yaw [−90,90], pitch/roll [−180,180]. Cu calibrare,
`R_neutru.T @ R_curent` schimbă reperul. V3 nu documentează aceste convenții.
Lucrarea V1 descrie solvePnP/Rodrigues/RQDecomp și scalare pentru unele coloane,
dar acestea nu stabilesc definiția unghiurilor mici din CSV-ul V3.

`eye_features.py`: x pornește de la primul canthus spre al doilea și se împarte
la lățimea ochiului; y urmează axa către pleoapa inferioară și se normalizează
la apertura ochiului. Originea este locală, nu colțul imaginii/ecranului.
`iris_center` global normalizat există intermediar, dar exportul folosește
`iris_position`. `gaze_delta` este diferență față de referința individuală.
Ochii închiși/iris invalid produc None și flag de indisponibilitate.

Am inspectat și exportul local de 791 rânduri
`../results/pdf/S01/864f4fd406724ef78d7186fd3644c9fc/measurements.csv`, SHA256
`b736a2d1111ba6d5057a99ee0ea465832d36c938d200f9cfa0e145a4006dd36a`.
Yaw este [−48,5691;−4,9097] grade, pitch [−18,6537;11,3497], roll
[−35,6560;21,0306]. Iris left_x [0,2409;0,7804], left_y [0,0612;0,6124],
right_x [0,0769;0,7130], right_y [0,0057;0,5811]. Disponibilitățile sunt
791/791/790 pentru yaw/pitch/roll și 790/790/789/789 pentru iris.
Acest fișier verifică formatul/range-urile, fără etichete independente;
nu intră în antrenare sau în evaluarea clasificatorului.

## Condițiile unei integrări viitoare

1. Obținerea codului extractor V3 și a convențiilor camerei/imaginii/ecranului,
   inclusiv oglindire, rezoluție, semne, unități și normalizări originale.
2. Un set autorizat de cadre pereche, procesate cu ambele extractoare. Măsurarea
   erorilor/agreement pe fiecare caracteristică, no-face, multiple fețe,
   ocluzii și calibrare; split pe participanți pentru validarea adaptorului.
3. Export versionat cu unități, rezoluție și definiții explicite ale detectorilor.
   Păstrarea source/run/frame/time/track/epoch și respingerea rezultatelor vechi.
4. Ori implementarea caracteristicilor lipsă, ori reantrenare pe caracteristici
   comune validate; nici mediana din train nu justifică inventarea unui senzor absent.
5. Evaluare externă cu adnotare independentă de indicii utilizați ca intrări,
   apoi decizie separată de integrare și prezentare în UI.

Până atunci `predict_p2` întoarce `INCOMPATIBLE_INPUT` cu motiv și context,
`NO_FACE` pentru absență confirmată și probabilități None. DTO-uri din cadre
diferite ori fără identitate completă sunt respinse. Nu există conversie
grade→V3, fallback geometric sau activare automată. Varianta D este doar
proxy de prezență antrenat pentru comparație; subsetul strict validat este gol.

Surse primare: [V3](https://data.mendeley.com/datasets/smzggbnkd2/3),
[metodologia V1, secțiunile 4.4–4.7](https://pmc.ncbi.nlm.nih.gov/articles/PMC10694051/).
