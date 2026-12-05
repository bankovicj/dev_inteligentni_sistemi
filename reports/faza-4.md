**RupAI – Uočavanje Putnih oštećenja uz AI**
Inteligentni sistemi 2026/27, Elektronski fakultet u Nišu · Faza 4: Razvoj MVP-a i dorade · 05.12.2026.
Tim: Nikola Begović (2396), Jovan Banković (2377)

---

> **Radna verzija.** Delovi označeni sa ⚠ čekaju snimanje naših test vožnji i prezentaciju MVP-a. Brojevi u tim delovima se upisuju tek kad budu izmereni.

## 1. Šta je MVP

RupAI pretvara telefon u vozilu u senzor. Telefon tokom vožnje snima put, GPS poziciju i potrese. Server na snimku prepoznaje udarne rupe i pukotine, potvrđuje ih i locira senzorima, spaja nalaze iz više vožnji, boduje ih po ozbiljnosti i za ozbiljna i potvrđena oštećenja sam pravi prijavu nadležnima. Dispečer službe održavanja sve to vidi na veb mapi Niša sa listom „šta prvo popraviti“.

MVP pokriva ceo lanac, od snimanja do prijave, i radi na običnom laptopu bez grafičke kartice.

## 2. Arhitektura

![Arhitektura sistema: telefon, veb aplikacija, server i koraci obrade vožnje](img/arhitektura.svg)

*Slika 1. Telefon snima vožnju u pregledaču (bez instaliranja aplikacije) i šalje video i senzore serveru. Server obradi vožnju u pozadini, kroz osam koraka. Narandžasto su označene AI komponente.*

- **Telefon:** snima preko veb stranice. Kameru i senzore pregledač daje samo preko HTTPS-a, pa telefon do našeg računara stiže kroz HTTPS tunel (ngrok), bez postavljanja na server.
- **Server:** jedna Python aplikacija sa jednim fajlom baze (SQLite). Nema dodatnih servisa ni redova poruka.
- **Rad bez modela i interneta:** detektor i određivanje ulice imaju zamenski režim. Tako razvoj, testovi i demonstracija ne zavise od grafičke kartice ni od interneta.

## 3. Implementirane AI komponente

| # | Komponenta | Kako radi | Stanje |
|---|---|---|---|
| 1 | **Prepoznavanje oštećenja** | YOLO „nano“ (konvoluciona mreža), dotreniran na podskupu skupa RDD2022 (Češka, Norveška, Japan, Indija; 16 619 slika, 4 klase). Server uzima 2 kadra u sekundi, a kadrove dok vozilo stoji preskače. | Gotovo; konačni model (100 epoha treninga) je u upotrebi |
| 2 | **Potvrda i lociranje (fuzija senzora)** | Kamera vidi rupu nekoliko metara ispred vozila, pa se udar očekuje kasnije. Ako akcelerometar u naredne 3 s oseti udar, nalaz je **potvrđen**, a lokacija je mesto udara. Udar se traži u jačini ubrzanja, pa ne zavisi od toga kako je telefon okrenut u držaču. | Gotovo |
| 3 | **Spajanje nalaza iz više vožnji** | Nalaz se pripaja najbližem poznatom oštećenju iste vrste u krugu od 10 m; ako takvog nema, nastaje novo oštećenje. Oštećenja zadržavaju stalni broj, za koji se vezuju status i prijava. | Gotovo |
| 4 | **Ocena ozbiljnosti i prioriteta** | Ocena 0–100 je ponderisan zbir četiri signala: vrste, veličine na slici, jačine udara i broja vožnji. Prioritet je ocena pomnožena važnošću ulice (tip puta iz OpenStreetMap-a). | Gotovo; ⚠ kalibracija težina na našim snimcima |
| 5 | **Odluka o automatskoj prijavi** | Prijava se pravi sama kad je oštećenje **ozbiljno** (ocena ≥ 65) i **nezavisno potvrđeno** (udarom ili sa bar dve vožnje). Tekst se pravi po fiksnom šablonu, bez LLM-a, pa je isti ulaz uvek isti tekst. | Gotovo |
| 6 | **„Verovatno popravljeno“** (dodatak) | Ako dve uzastopne vožnje prođu pored oštećenja, kamera gleda u to mesto, a model ga ne vidi, sistem predlaže da je popravljeno. Status se menja samo kad dispečer to potvrdi. | Gotovo |

**Primer ocene.** Udarna rupa koja zauzima 3 % kadra, sa udarom od 7,9 m/s², viđena u 2 vožnje, dobija ocenu ≈ 74, odnosno visoku ozbiljnost. Na bulevaru je njen prioritet 74, a u sporednoj ulici ≈ 61. Formula je namerno pravilo, a ne naučen model. Podataka o „stvarnoj ozbiljnosti“ nema, pa nema ni na čemu da se trenira. Pravilo se uz to lako objašnjava: tačno se vidi zašto je neka rupa na prvom mestu.

## 4. Šta korisnik može da uradi

| Korisnik | Funkcionalnost |
|---|---|
| Vozač | Snima vožnju telefonom, uz prikaz GPS signala i udara uživo; posle „Stop“ vožnja se sama šalje. Ako slanje ne uspe, snimak se može sačuvati na telefon. Umesto snimanja može se otpremiti i gotov snimak sa podacima senzora. |
| Dispečer | Mapa sa obojenim oštećenjima i lista prioriteta (ili po ozbiljnosti, ili najskorije viđena); ulice sa najviše oštećenja; filteri po vrsti, ozbiljnosti, statusu, opštini, potvrdi udarom i „verovatno popravljeno“; detalj oštećenja sa kadrom, podacima i istorijom nalaza; promena statusa (novo → prijavljeno → u popravci → popravljeno / odbačeno); prijava (automatska ili jednim klikom) koja se kopira ili preuzima. |
| Svi | Pregled vožnji (ruta, nalazi, broj automatskih prijava) i provera modela na pojedinačnoj fotografiji puta. Aplikacija radi i na telefonu. |

![Mapa sa listom prioriteta i izabranim oštećenjem](img/mvp-mapa.jpg)

*Slika 2. Mapa sa listom prioriteta. Izabrana rupa na Bulevaru Nemanjića je potvrđena udarom i viđena u dve vožnje, pa ju je sistem sam prijavio. Prikazani su demo podaci.*

![Detalj oštećenja sa automatski napravljenom prijavom](img/mvp-detalj.jpg)

*Slika 3. Detalj oštećenja: kadar sa označenim oštećenjem, podaci i automatski napravljena prijava. Kadar je sintetička slika iz demo podataka.*

## 5. Rezultati

### 5.1 Model na test delu skupa RDD2022

Test deo ima 1 681 sliku koje model nije video tokom treninga.

| Model | mAP50 | mAP50-95 | Precision | Recall | mAP50 za rupe |
|---|---|---|---|---|---|
| YOLO nano, bazni trening (30 epoha) | 0,441 | 0,204 | 0,540 | 0,422 | 0,421 |
| **YOLO nano, konačni trening (100 epoha)** | **0,475** | **0,219** | **0,559** | **0,469** | **0,483** |

Konačni model po vrsti oštećenja:

| Vrsta | Precision | Recall | mAP50 |
|---|---|---|---|
| Uzdužna pukotina | 0,534 | 0,390 | 0,402 |
| Poprečna pukotina | 0,507 | 0,392 | 0,373 |
| Mrežasta pukotina | 0,633 | 0,634 | 0,644 |
| Udarna rupa | 0,564 | 0,460 | 0,483 |

![Normalizovana matrica konfuzije konačnog modela na test delu](img/model-matrica-konfuzije.png)

*Slika 4. Matrica konfuzije konačnog modela (D00 uzdužna, D10 poprečna, D20 mrežasta pukotina, D40 udarna rupa; „background“ je put bez oštećenja). Kolone su stvarne klase, a redovi ono što je model prepoznao.*

**Šta rezultati pokazuju:**
- Duži trening je popravio sve vrste oštećenja, a najviše udarne rupe (mAP50 0,421 → 0,483). Model nalazi više oštećenja, a preciznost nije pala.
- Model retko meša vrste oštećenja (najviše 6 %). Glavna greška je to što propušta oštećenja ili ih „vidi“ na zdravom putu. Skoro polovina lažnih nalaza su „uzdužne pukotine“: ivice, spojevi asfalta i senke u pravcu puta.
- Mrežaste pukotine se najlakše prepoznaju, a tanke uzdužne i poprečne pukotine najteže.
- Posle oko 75. epohe rezultat više ne raste. Dalji napredak bi zato došao od drugačijih podataka (na primer, sa naših ulica), a ne od dužeg treninga.

**Prag pouzdanosti.** Model uz svaki nalaz daje i pouzdanost od 0 do 1, a sistem prihvata samo nalaze iznad praga. Izabran je prag 0,25:

| Prag | Precision | Recall | Precision za rupe | Recall za rupe |
|---|---|---|---|---|
| **0,25** | **67 %** | **40 %** | **66 %** | **40 %** |
| 0,35 | 76 % | 31 % | 77 % | 33 % |
| 0,50 | 85 % | 19 % | 88 % | 19 % |

Kod nas je odziv važniji od preciznosti na pojedinačnom kadru, iz dva razloga:
- ista rupa se vidi u više uzastopnih kadrova, pa je dovoljno da je model uhvati u jednom;
- automatska prijava ionako traži potvrdu udarom ili drugom vožnjom, pa pojedinačni lažni nalaz ne stiže do nadležnih.

**Brzina na običnom laptopu, bez grafičke kartice:** ~20 ms po kadru. Snimak od 56 s obrađen je za 4 s, pa 2 minuta vožnje traje oko 10 s.

### 5.2 Naši snimci (studija slučaja)

| Snimak | Oštećenja (ručno popisana) | Nađeno tačno | Lažno | Propušteno | Precision | Recall | Automatski prijavljeno |
|---|---|---|---|---|---|---|---|
| ⚠ vožnja 1 | | | | | | | |
| ⚠ vožnja 2 (ista ulica) | | | | | | | |

⚠ *Dve vožnje iste ulice se snimaju telefonom. Za svaku se gledanjem videa ručno popisuju oštećenja, a sistem sam računa preciznost i odziv. Kadrovi sa ovih snimaka ne ulaze u trening.*

### 5.3 Provera sistema

- **160 automatskih testova:** svaka AI komponenta (fuzija, spajanje, ocena, pravilo za prijavu, predlog „popravljeno“) ima testove sa poznatim ulazom i očekivanim izlazom.
- **Ceo lanac sa zamenskim detektorom:** sve simulirane rupe iz probne vožnje (4 od 4) su nađene i potvrđene udarom.
- **Ponovljena vožnja** ne pravi duplikate, nego postojećim oštećenjima povećava broj vožnji.
- **Snimanje u pregledaču** je provereno do kraja: snimak od 9 s je obrađen za 2 s, sa 19 kadrova i 3 udara.
- **Pokretanje od nule:** projekat se pokreće samo po uputstvu, u praznom folderu (Linux).

## 6. Primedbe sa prezentacije i šta je ispravljeno

| Ko | Primedba | Šta smo uradili |
|---|---|---|
| ⚠ | | |

⚠ *Prezentacija MVP-a još nije održana.*

**Dorade u odnosu na plan iz faza 2 i 3**, urađene tokom razvoja:

- predlog „verovatno popravljeno“, da mapa ne bi gomilala odavno popravljene rupe;
- filter po opštini i drugačiji izgled oznake za prijavljena oštećenja na mapi;
- jasne poruke kad server ne radi ili podataka još nema;
- prilagođen prikaz za telefon.

## 7. Ograničenja

- **Domen:** model je učen na putevima drugih zemalja, pa se na našim ulicama očekuje pad tačnosti (⚠ koliki, pokazaće tabela 5.2).
- **Veličina, ne dubina:** jedna kamera ne meri dubinu rupe; jačina udara je delimična zamena.
- **Tačnost GPS-a** je 3–10 m, približno koliko i radijus spajanja, pa se dve bliske rupe mogu spojiti u jednu.
- **Važnost ulice** se procenjuje po tipu puta, jer javni podaci o saobraćaju za Niš ne postoje.
- **Obrada je naknadna:** dok se snima, ekran telefona mora biti upaljen, a računar sa serverom uključen.
- **Prijava se ne šalje:** pravi se i čuva, a šalje se ručno.
- **Privatnost:** snimci mogu sadržati lica i tablice; za stvarnu upotrebu potrebno je zamagljivanje.

## 8. Do konačne verzije MVP-a

1. Snimanje dve vožnje iste ulice telefonom, ručni popis oštećenja i merenje (5.2).
2. Provera praga pouzdanosti i kalibracija težina ocene na tim snimcima.
3. Prezentacija MVP-a, upis primedbi (6) i ispravke, pa konačna verzija.
