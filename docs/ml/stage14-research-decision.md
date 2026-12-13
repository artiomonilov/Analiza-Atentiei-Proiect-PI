# Etapa 14 — decizia privind direcția ML

2 decembrie 2026. Decizie de cercetare, fără antrenare sau integrare nouă.
[Auditul datelor și evaluării](stage14-data-quality-audit.md) documentează
sursele și limitele care susțin această recomandare.

**Recomandare:** conservarea tuturor implementărilor; următoarea etapă să fie
definirea și auditarea unor etichete independente pentru comportamente vizuale
observabile, urmată de o decizie autorizată asupra colectării/pilotului.
DAiSEE 0–3 rămâne un benchmark exploratoriu. GRU rămâne o ipoteză condiționată,
nu următorul experiment pornit automat.

B ROI are validation accuracy 52,9454%, balanced accuracy 27,8923%, macro-F1
0,262671 și MAE 0,518678. Baseline-ul mediană/majoritate pe aceeași cohortă
are accuracy 56,9684%, balanced 25%, macro-F1 0,181465 și MAE 0,446121.
Îmbunătățirea B față de A nu rezolvă recall-ul zero al claselor 0/1 și nu
trece toate criteriile. Aceasta nu demonstrează imposibilitatea sarcinii,
dar nu justifică un pilot ML de engagement în aplicație cu pachetele actuale.

## Compararea celor trei obiective

| Aspect | A. DAiSEE ordinal 0–3 | B. Comportamente vizuale observabile | C. Reprezentări temporale / GRU |
|---|---|---|---|
| Date necesare | Mai multe exemple 0/1 de la persoane și sesiuni independente; voturi originale sau re-adnotare; metadata de înregistrare | Video autorizat cu repere cameră/ecran, condiții documentate și etichete manuale independente la nivel de eveniment/fereastră | Secvențe ordonate, timpi reali, densitate de eșantionare adecvată evenimentelor, țintă temporală verificată; aceleași grupuri independente |
| Calitatea etichetelor | Agregate pe clip, sever dezechilibrate, acord local necunoscut; nu sunt atenție cognitivă | Definiții operaționale verificabile și voturi păstrate; calitatea trebuie măsurată înainte de antrenare | Moștenește limitele țintei A sau B; GRU nu îmbunătățește validitatea unei etichete |
| Compatibilitate cu aplicația | Adaptor P2 ROI/ImageNet și pachet P1 nou, paritate, indisponibilitate; A/B nu sunt direct RealPredictor | Geometria actuală poate fi intrare pentru unele comportamente, după verificarea unităților; multe ținte cer calibrare și noi exporturi/adnotări | P2 trebuie să păstreze ordinea, timpii, trackul și resetările; existența unei clase GRU în cod nu validează datele ori pachetul |
| Cost | Software incremental mic/mediu; cost mare pentru date rare și adnotări independente | Mediu/mare pentru protocol, adnotare și acord; infrastructura geometrică existentă este reutilizabilă | Mediu/mare pentru cache temporal, buget hardware, antrenare și controale; datele/adnotarea rămân costul dominant |
| Generalizare | Risc ridicat: clase rare, expresii individuale, contexte și validation reutilizat | Risc mai ușor de delimitat, dar dependent de cameră, ocluzii și condiții; nu transferă automat la alte săli/dispozitive | Risc ridicat de memorare a persoanei, sesiunii, fundalului sau dinamicii camerei; mai multă capacitate poate agrava lipsa datelor |
| Acceptare | Porțile originale simultane plus confirmare nouă independentă; un protocol viitor trebuie să includă recall pe clase rare și CIs pe persoane | Acord între adnotatori, metrici per comportament și disponibilitate, CIs și praguri preregistrate pe date noi | Depășirea mean pooling pe aceleași date/buget, avantaj care depinde de ordinea temporală, fără regresie pe clase/coverage |
| Pilot autorizat | Numai după trecerea porților, confirmare externă, adaptor verificat și aprobare explicită; prezentare ca etichetă DAiSEE | Pilot limitat la comportamentele definite, cu consimțământ/autorizare, etichete independente și raportarea indisponibilității | Numai după justificarea informației temporale, evaluare independentă și verificarea latenței/memoriei/contextului P2 |

## A. Condiții pentru continuarea clasificării ordinale

Nu se schimbă istoric etichete, splituri, excluderi sau criterii. Nu se
transformă automat 0/1 și 2/3 în „neatent/atent”. O asemenea etichetă ar fi
o sarcină nouă și ar cere definiție, adnotare și validare separate.

O continuare DAiSEE are sens dacă se poate documenta un target reproductibil
și un suport util al nivelurilor rare pe persoane noi. Prioritatea este
obținerea voturilor/numărului de adnotatori, istoricului agregării și ID-urilor
de sesiune, apoi o re-adnotare oarbă, independentă, a unui eșantion stratificat
pe clasă/persoană/ROI. Include clipuri cu ROI indisponibil; nu folosi numai
exemplele „ușoare”. Diferențele de opinie se păstrează, nu se înlocuiesc
automat cu predicția modelului. Se salvează separat voturile noi, protocolul
și versiunea țintei; eticheta oficială rămâne intactă.

Porțile originale rămân macro-F1 ≥baseline+0,05, balanced ≥baseline+0,05,
MAE ≤mediană−0,05, cu suporturile minime, plus confirmare independentă.
Pentru un nou protocol propunem și o limită inferioară CI pentru recall-ul
fiecărei clase, un prag explicit de acoperire și o regulă pentru subgrupurile
cu suport insuficient. Valorile acestora trebuie fixate înainte de rezultate,
în funcție de utilizare; nu sunt deja acceptate sau validate.

Dacă acordul între adnotatori pentru 0/1 este slab ori suportul independent
rămâne insuficient, sarcina ordinală trebuie restrânsă la cercetare benchmark
sau revizuită explicit. Un scor mai mare obținut pe aceeași validation nu
înlocuiește această condiție.

## B. Propunerea pentru următoarea etapă

Selectați inițial unul sau două comportamente observabile, fiecare cu rubrică
separată. Exemple de definiții de lucru, încă nevalidate:

- Orientarea capului față de o țintă vizuală calibrată, cu repere fizice și
  intervale temporale manuale; nu se numește automat „privire pe ecran”.
- Închiderea vizibilă a ochilor, cu început/sfârșit și convenție pentru
  ocluzii; clipirile și închiderea prelungită sunt evenimente distincte.
- Vizibilitatea feței și ocluzia ca etichete de disponibilitate, distincte
  de orice comportament sau stare mentală.

Rubrica trebuie să precizeze unitatea (cadru/eveniment/fereastră), pragurile
temporale, cine poate fi etichetat, cazurile ambigue și `unknown`. Adnotatorii
nu văd scorurile, pragurile EAR/yaw ale algoritmului sau etichetele DAiSEE.
Etichetele create direct din aceleași praguri folosite ca intrare ar testa
reproducerea regulii, nu un comportament validat independent.

Propunere de fezabilitate, care necesită autorizare și dimensionare: 20–30
participanți noi, condiții variate și mai multe înregistrări/persoană; pentru
fiecare țintă să existe evenimente pozitive și negative de la cel puțin zece
persoane, nu multe evenimente de la una singură. Un obiectiv inițial de
50 evenimente/clasă este numai un prag de fezabilitate, nu calcul de putere
statistică sau garanție de CI îngust. Mărimea finală se stabilește din precizia
CI dorită, prevalență și corelația pe persoane.

Două sau mai multe adnotări independente, adjudecare documentată și evaluarea
acordului preced antrenarea. Propunere inițială pentru negocierea protocolului:
κ/α ≥0,70 cu CI și analiză a dezacordurilor; pe holdout independent,
precision ≥0,80, recall ≥0,70, macro-F1 ≥0,75 pentru fiecare comportament
definit, plus prag explicit de coverage și toleranță temporală pentru
evenimente. Aceste numere sunt **propuneri**, nu rezultate sau praguri deja
aprobate; limita inferioară CI și costul erorilor trebuie fixate înaintea
experimentului. Dacă rubricile nu produc acord suficient, se revizuiesc și
se repetă adnotarea înainte de a optimiza un model.

Un pilot poate porni numai cu scop și participanți autorizați, retenție și
acces definite, model/preprocesare înghețate, paritate pe sursele reale și
criterii trecute pe date noi. Pilotul afișează numai comportamentele validate,
contextul și indisponibilitatea, fără procente de atenție cognitivă. Integrarea
rămâne în P1/P2/P3 existentă, cu unicul lucrător ML; necesită o aprobare nouă.

## C. Când merită GRU

**Acum: nu porniți GRU.** Mean pooling nu a trecut criteriile; analiza prezentă
arată dezechilibru, disponibilitate neuniformă și informații insuficiente
despre fiabilitatea etichetelor. Nu demonstrează că ordinea temporală este
semnalul lipsă. Cele zece cadre la 1 Hz nu pot descrie sigur evenimente rapide
dintre eșantioane, precum o clipire; GRU nu poate recupera cadre neobservate.

Un experiment temporal ar fi justificat ulterior dacă un audit cu referințe
independente arată că dinamica, nu numai postura medie, definește ținta,
timpii și identitatea trackului sunt sigure, există suport per clasă/persoană
și modelul static are erori explicabile prin pierderea ordinii. Înainte de
rulare se preregistrează un singur buget și numărul de comparații.

Comparația necesară: mean pooling și GRU cu același backbone, cadre, persoane,
eligibilitate și buget; un control cu ordine amestecată verifică dacă avantajul
depinde efectiv de timp. Dacă se crește frecvența sau se schimbă ROI, se
include un mean pooling pe exact acele noi intrări, pentru a nu atribui GRU
câștigul din date suplimentare. Raportați MAE/macro-F1/balanced, recall per
clasă, coverage, latență și memorie; CIs paired pe participanți și criterii
de non-regresie sunt fixate înainte. Un câștig numai pe validation reutilizat
nu autorizează pilotul.

## Protocol de evaluare independentă propus

1. Înghețați manifestul, sensul țintei, preprocesarea, excluderile, modelul,
   baseline-urile, seedurile, bugetul și criteriile înainte de datele finale.
2. Rețineți ID-uri reale de participant și înregistrare/sesiune, cu proveniență
   și permisiuni. Toate clipurile aceleiași persoane și înregistrări rămân
   în același grup. Verificați duplicate exacte, near-duplicate și continuități
   de înregistrare; nu inventați sesiuni din cifrele numelor de fișier.
3. Pentru dezvoltare, folosiți folduri grupate pe persoane și, unde este
   fezabil, stratificare a suportului claselor la nivel de grup. Dacă o clasă
   nu are persoane suficiente în fold, raportați limita; nu mutați clipuri
   ale aceleiași persoane ca să fabricați suport.
4. Rezervați un nou holdout autorizat, pe persoane/înregistrări independente,
   cu custodie separată de selecția modelului. Datele DAiSEE test deja văzute
   sunt benchmark istoric. Un resplit al acelorași persoane cunoscute nu
   restabilește o confirmare externă neatinsă.
5. Adnotatori independenți, orbi la model, cu rubrică fixată. Păstrați voturi,
   adnotator, timpi, încredere și adjudecare. Calculați acord și CIs (κ ponderat
   pentru ordinal, α adecvat scalei/missingness); absența voturilor se raportează.
6. Raportați prevalențe, suport per persoană/clasă, toate indisponibilitățile,
   metrici condiționate de eligibilitate și acoperirea pe populația autorizată.
   Nu excludeți tacit `unknown` și nu îl transformați în clasă negativă.
7. Folosiți bootstrap grupat pe participanți și diferențe paired pentru
   modele pe aceleași cazuri; separați incertitudinea de seed de cea a
   persoanelor. Raportați calibrarea și pragurile de abstinență numai dacă
   sunt fixate/calibrate fără acces la holdout.
8. Evaluați holdout-ul o singură dată după selecție, cu raportarea tuturor
   rezultatelor preregistrate. Un eșec cere revizuirea cercetării și altă
   confirmare viitoare, nu retunare repetată până când același test este trecut.

## Date suplimentare cu cea mai mare valoare

Voturile originale DAiSEE și referințele expert ar permite cuantificarea
ambiguității; ID-urile sesiunilor/înregistrărilor ar îmbunătăți verificarea
independenței. Exemple 0/1 de la persoane noi ar reduce problema suportului,
fără a presupune că simpla multiplicare a clipurilor rezolvă etichetele.
Pentru aplicație, cele mai utile sunt clipuri autorizate cu comportamente
operațional definite, condiții de cameră/iluminare/ocluzii și adnotări
independente, inclusiv cazuri cu ROI indisponibil.

Nu s-a colectat, descărcat, reetichetat sau antrenat nimic în acest audit.
Pasul următor recomandat este un protocol de etichetare și fezabilitate B,
revizuit de echipă; abia după autorizare urmează datele și un eventual pilot.
