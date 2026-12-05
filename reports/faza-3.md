**RupAI – Uočavanje Putnih oštećenja uz AI**
Inteligentni sistemi 2026/27, Elektronski fakultet u Nišu · Faza 3: Izbor tehnologija i skupova podataka · 05.12.2026.
Tim: Nikola Begović (2396), Jovan Banković (2377)

---

## 1. Definicija problema i funkcionalnosti (korigovano iz faze 2)

**Problem.** Udarne rupe i pukotine nadležne službe otkrivaju sporo: obilazak terena je povremen, a prijave građana su neujednačene (bez tačne lokacije, fotografije i procene ozbiljnosti). Zato popravke nisu raspoređene po ozbiljnosti oštećenja i važnosti ulice.

**Rešenje.** Telefon u vozilu snima put, GPS poziciju i potrese. Sistem prepoznaje oštećenja na snimku, potvrđuje ih i locira senzorima, spaja nalaze iz više vožnji, boduje ih i za ozbiljna i potvrđena sam pravi prijavu. Rezultat je veb mapa sa listom prioriteta.

| Ciljna grupa | Uloga |
|---|---|
| Služba za održavanje puteva (primarni korisnik) | Mapa, lista prioriteta, prijave, promena statusa |
| Vozači i flote: taksi, dostava, gradski prevoz, volonteri (izvor podataka) | Snimaju vožnje telefonom preko browser-a |
| Građani, lokalna samouprava, mediji (sekundarni) | Pregled mape |

**Osnovne funkcionalnosti:** snimanje vožnje telefonom ili otpremanje snimka, praćenje obrade, mapa sa filterima i lista prioriteta, detalj oštećenja sa fotografijom, upravljanje statusom (novo → prijavljeno → u popravci → popravljeno / odbačeno), prijava po šablonu.

**AI funkcionalnosti**

| # | Funkcionalnost | AI tehnika |
|---|---|---|
| 1 | Prepoznavanje rupa i pukotina na snimku | Detekcija objekata (YOLO), dotrenirana na RDD2022 |
| 2 | Potvrda i lociranje nalaza | Fuzija kamere, GPS-a i akcelerometra; detekcija udara u signalu |
| 3 | Spajanje nalaza iz više vožnji | Inkrementalno prostorno klasterovanje |
| 4 | Ocena ozbiljnosti i prioriteta, odluka o automatskoj prijavi | Višekriterijumsko bodovanje (ekspertska pravila) i pravilo odlučivanja |

**Van opsega MVP-a:** nativna mobilna aplikacija, detekcija u realnom vremenu na telefonu, korisnički nalozi, stvarno slanje prijava, LLM asistent, merenje dubine rupe, stvarni podaci o saobraćaju.

**Šta je usklađeno sa trenutnim stanjem:**
- Test skup su dve naše vožnje iste ulice, sa ručno popisanim oštećenjima. Kadrovi iz njih ne ulaze u trening.
- Za razvoj se koristi javni snimak vožnje i simulirana telemetrija duž stvarne ulice u Nišu. Ovo služi samo za proveru toka obrade, a ne za merenje tačnosti.

## 2. Tehnologije i alati

| Sloj | Izbor | Zašto | Razmatrane alternative |
|---|---|---|---|
| Server | **Python + FastAPI** | Ceo ML ekosistem je u Python-u; FastAPI daje validaciju ulaza i automatsku dokumentaciju API-ja | Flask (bez validacije i dokumentacije), Django (pretežak za MVP) |
| Baza | **SQLite + SQLModel** | Nema instalacije, jedan fajl, dovoljno za stotine oštećenja | PostgreSQL + PostGIS (traži server; rastojanja računamo sami, haversine formulom) |
| Pozadinska obrada | Ugrađeni pozadinski zadaci FastAPI-ja | Bez dodatnih servisa; jedna vožnja se obradi za minut-dva | Celery + Redis (potrebno tek za više korisnika istovremeno) |
| Video | **OpenCV** | Standard za čitanje kadrova i crtanje okvira | – |
| Geokodiranje | **Nominatim (OpenStreetMap)** | Besplatno, bez ključa; daje ulicu, opštinu i tip puta | Google Geocoding (ključ, plaća se) |
| Prijave | Šablon u Python-u | Deterministično, testabilno, bez troška i interneta | LLM: trošak, nedeterminizam, rizik od izmišljanja |
| Veb aplikacija | **React + Vite + TypeScript** | Brz razvoj; TypeScript pri kompajliranju hvata neslaganja sa API-jem | Vue, čist JavaScript |
| Mapa | **Leaflet + OpenStreetMap** | Besplatno, bez API ključa | Google Maps, Mapbox (ključ, limiti) |
| Snimanje telefonom | **Browser API-ji** za kameru, GPS i akcelerometar | Isti kod za Android i iPhone, bez instalacije; video i senzori dele isti sat, pa su sinhronizovani | Nativna aplikacija (višestruko više posla) |
| Pristup sa telefona | **ngrok** (HTTPS tunel do našeg računara) | Browser daje kameru i senzore samo preko HTTPS-a; nema servera ni deploy-a | Deploy na hosting, lokalni sertifikat; rezerva Cloudflare tunel |
| Trening modela | **Google Colab (GPU)**; rezerva: računar sa AMD Radeon RX 6800 XT (ROCm) | Na CPU-u jedna epoha traje ~30 min; besplatan Colab GPU nije uvek dostupan, pa postoji rezerva sa istom skriptom | – |

### 2.1 AI biblioteke i pristupi

| Zadatak | Izbor | Alternative i zašto nisu izabrane |
|---|---|---|
| Detekcija oštećenja | **Ultralytics YOLO, nano varijanta** (`yolo11n`; za poređenje i noviji `yolo26n`), dotreniran sa COCO težina | **Faster R-CNN** (dvostepeni): bolji za sitne objekte, ali sporiji i sa složenijim treningom. **Veće YOLO varijante**: tačnije, ali sporije na CPU-u. **Segmentacija**: tačnija površina oštećenja, ali RDD2022 nema maske |
| Fuzija senzora | Sopstvena logika: intenzitet ubrzanja minus pokretna medijana, pa traženje pika u prozoru posle detekcije | Projekcija na vertikalnu osu (traži kalibraciju orijentacije telefona); ML klasifikator nad signalom (nemamo označene podatke) |
| Klasterovanje | Sopstveno inkrementalno dodeljivanje najbližem oštećenju u krugu od 10 m | **DBSCAN** (npr. scikit-learn): ponovo bi klasterovao sve tačke posle svake vožnje, pa ID-jevi oštećenja (za koje su vezani status i prijava) ne bi bili stabilni |
| Ocena i prijava | Ekspertska pravila (ponderisana suma) | Regresioni model (nema podataka o „stvarnoj ozbiljnosti“); fuzzy logika (teža za objašnjenje bez dobitka) |

Zašto YOLO nano: radi na CPU-u (procena ~50–150 ms po kadru), trening i evaluacija (mAP, matrica konfuzije) se rade u nekoliko linija, a model je mali (~6 MB).

## 3. Skupovi podataka

| Skup | Sadržaj | Odluka |
|---|---|---|
| **RDD2022** (Road Damage Dataset 2022) | Slike puteva iz vozila u 6 zemalja, oznake D00 uzdužna, D10 poprečna, D20 mrežasta pukotina, D40 udarna rupa | **Osnovni skup za trening**; koristi se podskup |
| Kaggle/Roboflow skupovi rupa | Stotine do par hiljada slika, samo klasa „rupa“, često ne iz perspektive vozila | Opciono, za dopunu klase rupa ako recall bude slab |
| **Naši snimci** | 2 vožnje iste ulice sa nekoliko jasno vidljivih rupa, snimljene telefonom, sa ručno popisanim oštećenjima | **Test skup MVP-a**; ne ulazi u trening |

### 3.1 Analiza RDD2022

Preuzet je ceo skup (13,3 GB). Licenca slika je **CC BY-SA 4.0**. Oznake postoje samo za trening deo svake zemlje, pa svoje validacione i test podele pravimo iz njega.

| Zemlja | Slike | Sa oštećenjem | D00 | D10 | D20 | D40 rupa |
|---|---|---|---|---|---|---|
| Kina (dron) | 2 401 | 1 919 | 1 426 | 1 263 | 293 | 86 |
| Kina (motocikl) | 1 977 | 1 934 | 2 678 | 1 096 | 641 | 235 |
| Češka | 2 829 | 1 072 | 988 | 399 | 161 | 197 |
| Indija | 7 706 | 3 223 | 1 555 | 68 | 2 021 | 3 187 |
| Japan | 10 506 | 7 900 | 4 049 | 3 979 | 6 199 | 2 243 |
| Norveška | 8 161 | 2 914 | 8 570 | 1 730 | 468 | 461 |
| SAD | 4 805 | 4 805 | 6 750 | 3 295 | 834 | 135 |
| **Ukupno** | **38 385** | **23 767** | **26 016** | **11 830** | **10 617** | **6 544** |

![RDD2022: instance oštećenja po zemlji i klasi](../backend/ml/rdd2022_stats.png)

*Slika 1. Broj instanci po zemlji i klasi u RDD2022.*

Zapažanja:
- **Rupa ima najmanje** (6 544, četiri puta manje od uzdužnih pukotina), a skoro polovina je iz Indije. Rupe su nam najvažnija klasa, pa je Indija neophodna.
- Dimenzije slika se razlikuju po zemljama (od 512×512 do ~4000×2000 u Norveškoj); velike slike smanjujemo na 1280 px po dužoj strani.
- U Češkoj, Norveškoj i Indiji većina slika nema nijedno oštećenje.
- Kineske slike su iz drona i sa motocikla, a američke iz Google Street View-a, pa se perspektiva razlikuje od telefona na šoferšajbni.

### 3.2 Izabrani podskup i podela

- **Zemlje:** Češka i Norveška (evropski putevi, najsličniji našim), Japan (najveći i najujednačeniji deo), Indija (najviše rupa). Kina i SAD su izostavljene zbog drugačije perspektive i malo rupa.
- **Slike:** sve sa bar jednim od četiri oštećenja, plus 10 % slika bez oštećenja (uči model da ne „vidi“ rupu svuda).
- **Podela 80/10/10 po blokovima od 50 uzastopnih slika.** Slike u RDD2022 su kadrovi iz vožnji, pa su susedne skoro iste. Nasumična podela bi stavila gotovo isti kadar i u trening i u test, pa bi rezultat bio previše dobar. Zato ceo blok ide u isti deo.

| Deo | Slike | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|
| trening | 13 340 | 12 203 | 5 005 | 7 099 | 4 839 |
| validacija | 1 598 | 1 480 | 572 | 880 | 610 |
| test | 1 681 | 1 479 | 599 | 870 | 639 |
| **ukupno** | **16 619** | | | | |

### 3.3 Podaci za razvoj i test

- **Razvoj:** javni snimak vožnje (Wikimedia Commons, CC BY-SA 4.0) i simulirana telemetrija duž Bulevara Nemanjića u Nišu (ruta iz OpenStreetMap-a). Služi samo da se proveri ceo tok obrade.
- **Test:** dve naše vožnje snimljene telefonom. Za svaku su ručno popisana oštećenja sa vremenom pojavljivanja u videu, a sistem sam računa precision i recall.

### 3.4 Licence

| Komponenta | Licenca / uslovi |
|---|---|
| RDD2022 | CC BY-SA 4.0 (potvrđeno kod autora skupa); uz rad se navodi citat autora |
| Ultralytics YOLO | AGPL-3.0; za akademski projekat u redu |
| OpenStreetMap podaci, Nominatim | ODbL; Nominatim dozvoljava najviše 1 zahtev u sekundi i traži identifikaciju aplikacije |
| Razvojni snimak vožnje | CC BY-SA 4.0 (Wikimedia Commons) |

## 4. Stanje na kraju faze

- **Urađeno:** analiza RDD2022, alat za pripremu podskupa i podelu, skripta i Colab notebook za trening i evaluaciju (tok proveren na malom uzorku), simulator telemetrije i razvojna vožnja, kostur servera i veb aplikacije (navigacija, mapa Niša).
- **Sledeće:** bazni trening (30 epoha) na GPU-u i prvi mAP, zatim razvoj MVP-a u fazi 4.
