# Dataseturi candidate și etapa video

Verificare documentară la 1 decembrie 2026. Nu au fost descărcate aceste
dataseturi. Numerele sunt cele declarate de autori, fără audit local al
fișierelor. Etichetele nu se reunesc într-un target comun.

| Dataset și sursă oficială | Acces, licență, dimensiune | Date și adnotare | P1, split și leakage; utilizare independentă |
|---|---|---|---|
| [DAiSEE](https://people.iith.ac.in/vineethnb/resources/daisee/index.html), [lucrare](https://arxiv.org/abs/1609.01885) | Formular; utilizare numai pentru cercetare, fără redistribuire către terți; condiții speciale pentru imagini publicate. 9.068 fragmente video anunțate, 112 utilizatori. | Video, patru dimensiuni boredom/confusion/engagement/frustration, câte patru niveluri; crowd annotation corelată cu adnotare de psihologi. | Cea mai apropiată de contractul ordinal P1. Verifică inventarul și participant IDs după acces; păstrează toată persoana și ferestrele sale într-un singur split, verifică partițiile oficiale. Cadrele vecine și contexte personale produc leakage dacă se împart aleator. Evaluează afect/engagement, nu labelul binar V3. |
| [PUZZLED, Edinburgh](https://groups.inf.ed.ac.uk/vision/DATASETS/PUZZLED/) | Download public pentru cercetare, cu citarea cerută. 10 videoclipuri de aproximativ 10 minute, câte un voluntar; FPS variabil. Nu este anunțată o licență CC generală. | Webcam în timpul aceleiași lecții; etichete pe secunde OK/Challenged/Lost/Bored, produse de student și trei cercetători. Studentul își mută privirea către panoul de etichetare. | Reutilizabil encoderul video, altă semantică de ieșire. Leave-one-participant-out, separare annotator și păstrarea intervalelor în persoană. Lecția comună și mutarea privirii la etichetare sunt confounderi. Bun studiu extern mic pentru struggle, fără echivalare cu V3. |
| [RWEAD #1](https://sites.google.com/view/rwead/rwead-1), [OSF](https://doi.org/10.17605/OSF.IO/453SH) | Pagina autorilor oferă OSF și CC BY 4.0. Setup attention: 14 filme la fiecare din două rezoluții; engagement: 8 filme audience într-un set, 104 audience +52 PoI în altul, plus disparity. Pagina are formulări numerice inconsecvente; inventarul exact rămâne de verificat. Numărul de persoane nu este stabilit în această inspecție. | RGB și disparity, camere sincronizate, ținte de privire cunoscute și comportamente cerute actorilor amatori; engaged-positive, engaged-negative, not-engaged, secvențe de 30–45s. | Adaptare de secvențe/cropuri, alte etichete. Grupează persoana, sesiunea, scena și toate camerele sincronizate. Nu pune două vederi ale aceluiași eveniment în train/test. Promițător pentru geometrie/PoI; comportamentul jucat nu validează atenția cognitivă naturală. |
| [EduGage](https://zikangleng.github.io/edugage/), [cod](https://github.com/ZikangLeng/EduGage) | Figshare, CC BY 4.0; 16 participanți, 64 vizionări, 699 evaluări, aproximativ 12h, 11 fluxuri din 6 dispozitive. | Senzori fiziologici, EEG și eye tracking; autoevaluări 1–5 ale dificultății de a acorda atenție în minutul anterior. Mai mare înseamnă dificultate mai mare. Ferestre de 44s, patru folduri pe participanți în benchmark. | Nu este intrare RGB directă compatibilă cu MobileNet/GRU. Necesită alt pipeline/fuziune și senzori; nu se fabrică aceste canale din webcam. Se folosesc foldurile pe persoane, fără ferestre suprapuse între splituri. Potențial de validare a unui construct complementar, nu transfer al targetului V3. |
| [MERICE, repository autori](https://github.com/Ashwitha-D/MERICE_Dataset), [înregistrare indicată](https://doi.org/10.15129/99f1acaf-4786-46f9-8be8-241967a045cb) | Autorii anunță acces la cerere la publicarea lucrării. DOI-ul indicat a întors 404 în această verificare. 1.188 clipuri de 10s. Licența fișierelor și participant IDs nu au fost confirmate. | Video din clase și CSV High/Medium/Low. Protocolul exact de adnotare/inter-rater agreement nu este stabilit din README; de cerut autorilor. | Encoder video posibil reutilizabil, trei niveluri necesită contract/configurație separat. Fără split acceptabil până la obținerea identităților persoanelor/sesiunilor și a drepturilor. Repetarea aceleiași clase/persoane poate produce leakage. Validare externă numai după rezolvarea acestor lipsuri. |

## Strategie DAiSEE separată

Obține autorizat accesul și termenii, apoi auditează fișierele, checksumurile,
clipurile lipsă și participant IDs. Folosește manifestul și infrastructura P1
existentă pentru RGB/cropuri faciale și secvențe MobileNetV3 + GRU. Configurează
explicit T, H, W, sampling după timpul media, normalizarea și ID-ul preprocesării
partajate cu P2. Nicio normalizare suplimentară în predictor.

Păstrează patru head-uri ordinale 0–3 pentru cele patru dimensiuni DAiSEE;
nu transforma engagement în labelul V3 și nu îl numi procent de atenție.
Pornește cu encoder preantrenat înghețat + GRU/head-uri, apoi compară cu un
baseline fără temporalitate. Selecția/ponderarea claselor și calibrarea se fac
numai pe train/validation. Testul final pe persoane separate este înghețat.
Nu antrenăm acum acest model și nu înlocuim ponderile `RealPredictor` existente.

Raportează macro-F1/balanced accuracy per dimensiune, matrice de confuzie,
erori ordinale și probabilități calibrate unde e cazul. Verifică absența
aceleiași persoane și a fragmentelor suprapuse în splituri, inclusiv prin
manifest și control manual. Folosește PUZZLED separat pentru transfer pe
struggle și RWEAD separat pentru verificarea geometriei/țintelor de privire.
Pentru utilizarea locală sunt necesare sesiuni autorizate ale aplicației cu
etichete independente și evaluare pe persoane noi; performanța DAiSEE singură
nu validează atenția cognitivă și nu validează numeric un adaptor V3.
