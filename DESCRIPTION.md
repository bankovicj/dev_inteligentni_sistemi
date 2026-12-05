# RupAI – opis projekta, odluke i rezultati

> Ovaj dokument je pisan za ljude: za nas, za profesora na odbrani i kao osnova za PDF izveštaj. Ovde stoji **šta** smo uradili, **zašto** baš tako, **šta smo odbacili** i **šta smo izmerili**. Tehnički ugovor (API, tabele, parametri) je u [ARCHITECTURE.md](ARCHITECTURE.md), a plan u [PLAN.md](PLAN.md).
>
> Pravilo: posle svake bitne odluke ili eksperimenta dopisuje se odgovarajuća sekcija i red u [Dnevniku rada](#14-dnevnik-rada).

---

## 1. Ukratko

**RupAI – Uočavanje Putnih oštećenja uz AI**

Udarne rupe i pukotine na kolovozu oštećuju vozila i izazivaju nezgode. Nadležne službe za njih saznaju sporo, iz prijava građana i povremenih obilazaka terena. Zato nema ažurne mape stanja ulica, a popravke se ne raspoređuju po ozbiljnosti.

RupAI pretvara telefon u vozilu u senzor. Tokom obične vožnje telefon snima put, beleži GPS poziciju i potrese (akcelerometar). Sistem zatim:

1. **prepoznaje** rupe i pukotine na snimku (računarski vid, YOLO);
2. **potvrđuje i locira** nalaz pomoću GPS-a i udara koji je osetio akcelerometar (fuzija senzora);
3. **spaja** nalaze iz više vožnji, tako da se ista rupa broji jednom (klasterovanje);
4. **boduje** svako oštećenje po ozbiljnosti i prioritetu popravke;
5. za oštećenja koja su ozbiljna i potvrđena **automatski pravi prijavu** nadležnima, po fiksnom šablonu.

Rezultat je veb mapa Niša sa oštećenjima i listom „šta prvo popraviti“.

Slogan: *„Ti voziš, RupAI prijavljuje.“*

---

## 2. Problem i ciljne grupe korisnika

### 2.1 Problem
- Oštećenja nastaju brzo, naročito posle zime (voda u pukotinama naizmenično se smrzava i odmrzava), a otkrivaju se sporo.
- Obilazak terena je skup i povremen. Prijave građana su neujednačene (bez tačne lokacije, bez fotografije, bez procene ozbiljnosti).
- Bez ažurne slike stanja popravke se ne raspoređuju po ozbiljnosti i prometnosti ulice.

### 2.2 Ciljne grupe

| Grupa | Ko | Šta dobija | Uloga u sistemu |
|---|---|---|---|
| **Primarni korisnik** | Služba za održavanje gradskih puteva (javno komunalno preduzeće, gradska uprava) | Ažurnu mapu oštećenja, listu prioriteta, gotove (i automatske) prijave | Koristi veb aplikaciju, menja statuse (prijavljeno → u popravci → popravljeno) |
| **Izvor podataka** | Vozači koji svakodnevno prelaze grad: taksi, dostava, gradski prevoz, komunalna vozila, volonteri | Manje štete na vozilu na duži rok; osećaj doprinosa | Telefon u držaču snima vožnju preko veb stranice `/record` (bez instalacije aplikacije) |
| **Sekundarni korisnici** | Građani, biciklisti i vozači trotineta, lokalna samouprava, mediji | Uvid u stanje ulica, transparentnost održavanja | Pregled mape (samo čitanje) |

### 2.3 Korisničke priče
- Kao **dispečer službe održavanja**, želim listu oštećenja sortiranu po prioritetu, da bih ekipe slao tamo gde je najpotrebnije.
- Kao **dispečer**, želim da sistem sam napravi prijavu sa lokacijom, fotografijom i ocenom kad je oštećenje ozbiljno i potvrđeno, a za ostala da je dobijem jednim klikom, da ne bih ručno pisao dopis.
- Kao **dispečer**, želim da označim da je oštećenje popravljeno ili da je detekcija lažna, da mapa ostane tačna.
- Kao **rukovodilac**, želim da na mapi filtriram oštećenja po opštini i ozbiljnosti, da vidim gde je stanje najgore.
- Kao **vozač-volonter**, želim da samo vozim, a da se snimak sam obradi i nalazi ucrtaju na mapu.
- Kao **građanin**, želim da vidim da li je rupa u mojoj ulici već evidentirana.

---

## 3. Funkcionalnosti

### 3.1 Osnovne (bez AI)
- Otpremanje vožnje (video + telemetrija) i praćenje obrade
- Mapa oštećenja sa filterima (vrsta, ozbiljnost, status, opština)
- Lista prioriteta
- Detalj oštećenja: fotografija, lokacija, istorija detekcija
- Upravljanje statusom: novo → prijavljeno → u popravci → popravljeno / odbačeno
- Prijava nadležnima po šablonu (ručno, jednim klikom), kopiranje i preuzimanje kao `.txt`
- Pregled vožnji (ruta, detekcije duž rute)

### 3.2 AI funkcionalnosti

| # | Funkcionalnost | AI tehnika | Zašto je AI potreban |
|---|---|---|---|
| 1 | Prepoznavanje oštećenja na snimku | Detekcija objekata (CNN, YOLO), transfer learning na RDD2022 | Ručni pregled sati snimaka nije izvodljiv |
| 2 | Potvrda i lociranje nalaza | Fuzija senzora (kamera + GPS + akcelerometar), detekcija pikova u signalu | Kamera sama daje lažne pozitive (senke, fleke, šahtovi, zakrpe); udar je nezavisna potvrda |
| 3 | Spajanje nalaza iz više vožnji | Prostorno klasterovanje | Bez toga bi jedna rupa postala 20 tačaka na mapi |
| 4 | Ocena ozbiljnosti, prioriteta i automatska prijava | Višekriterijumsko bodovanje (ekspertska pravila) + pravilo odlučivanja | Rangiranje kombinuje više nesigurnih signala; sistem sam odlučuje šta je dovoljno ozbiljno i pouzdano da se prijavi |

### 3.3 Skica ekrana

Wireframe četiri glavna ekrana (mapa sa listom prioriteta, detalj oštećenja sa prijavom, vožnje sa otpremanjem, snimanje telefonom): [reports/img/skica-ekrana.svg](reports/img/skica-ekrana.svg). Podaci na skici su ilustrativni.

### 3.4 Van opsega MVP-a (svesno)
Nativna mobilna aplikacija i snimanje u pozadini, detekcija u realnom vremenu na telefonu, nalozi i uloge korisnika, stvarno slanje prijava i integracija sa gradskim sistemima, LLM asistent za pitanja o stanju ulica, merenje dubine rupe, stvarni podaci o saobraćaju. Obrazloženja su u odlukama [O1](#o1-snimanje-telefonom-preko-browser-a-bez-nativne-aplikacije) i [O6](#o6-prijava-po-šablonu-bez-llm-a). Kako bi to izgledalo u pravom proizvodu, opisano je u [§4.3](#43-kako-bi-izgledao-pravi-proizvod).

---

## 4. Kako sistem radi: priča jedne vožnje

1. Vozač stavi telefon u držač i na stranici `/record` pritisne „Start“. Telefon snima **video**, a istovremeno beleži **GPS** (otprilike jednom u sekundi) i **akcelerometar** (50–60 puta u sekundi). Posle „Stop“ vozač pregleda snimak i pritisne „Otpremi“, pa se video i telemetrija šalju na server kao jedna celina. (Rezerva: običan video + simulirana telemetrija.)
2. Server iz videa uzima **2 kadra u sekundi** (kad vozilo stoji, preskače ih) i svaki šalje **YOLO modelu**. Model vraća okvire sa oznakom „rupa“ ili „pukotina“ i pouzdanošću.
3. Za svaki okvir se pita: **kada će auto preći preko ovoga?** Kamera vidi rupu nekoliko metara ispred, pa se očekuje udar sekundu-dve kasnije. Ako akcelerometar zaista pokaže udar u tom prozoru, nalaz je **potvrđen**, a lokacija je tačka na kojoj se udar desio. Ako udara nema, nalaz ostaje nepotvrđen: vozač je možda zaobišao rupu ili je u pitanju pukotina, koja ne trese.
4. Lociran nalaz se upoređuje sa poznatim oštećenjima. Ako u krugu od **10 m** već postoji oštećenje iste vrste, to je **isto oštećenje viđeno ponovo**. Ako ga nema, nastaje novo.
5. Svako oštećenje dobija **ocenu ozbiljnosti 0–100**, na osnovu vrste, veličine na slici, jačine udara i broja vožnji koje su ga videle. Ocena se zatim množi faktorom **važnosti ulice** (bulevar ima prednost nad sporednom ulicom) i tako nastaje prioritet.
6. Za nova oštećenja se iz OpenStreetMap-a dobijaju **ulica i opština**.
7. Ako je oštećenje **ozbiljno** (ocena ≥ 65) i **potvrđeno** (udarom ili sa bar dve vožnje), sistem sam pravi prijavu po šablonu i označava ga kao „prijavljeno“.
8. Na mapi se pojavljuju obojeni markeri. Dispečer otvara detalj, vidi automatsku prijavu ili je za manje oštećenje napravi jednim klikom.

### 4.1 Kako se MVP koristi: ko šta radi

U MVP-u nema naloga ni uloga: ko otvori aplikaciju, može sve. Uloge u tabeli su zamišljene, da se vidi kome je koji ekran namenjen.

| # | Ko | Gde | Šta radi |
|---|---|---|---|
| 1 | Vozač | `/record` na telefonu | Telefon u držač, „Start“, vožnja, „Stop“. Zatim pregled i „Otpremi“, ili čuvanje na telefonu za kasnije. Snimak i senzori se šalju **posle** vožnje, kao jedna celina. Ako je snimljen običnim telefonom ili kamerom, video i telemetrija se otpremaju na stranici „Vožnje“. |
| 2 | Sistem | u pozadini | Obrada kreće odmah posle otpremanja (status vožnje „u obradi“ → „obrađeno“ ili „greška“ sa porukom). Kraće traje od samog snimka. |
| 3 | Dispečer | mapa i lista prioriteta | Lista je sortirana po prioritetu. Filteri: vrsta, ozbiljnost, status, opština, samo potvrđeno udarom, samo „verovatno popravljeno“. |
| 4 | Dispečer | detalj oštećenja | Pogleda fotografiju sa okvirom i dokaze (broj detekcija i vožnji, udar). Ako je detekcija lažna (senka, šaht, zakrpa), označi je kao „odbačeno“. Ako je prava, pročita automatsku prijavu ili je napravi jednim klikom. |
| 5 | Dispečer | detalj oštećenja | Prijavu kopira ili preuzme kao `.txt` i prosledi ekipi, izvođaču ili nadležnom sektoru. Sistem prijavu **ne šalje sam**. Kako posao napreduje, dispečer menja status: „u popravci“, pa „popravljeno“. |
| 6 | Sistem | sledeće vožnje | Iste rupe se pripajaju postojećim oštećenjima, pa broj vožnji i ocena rastu. Kada vožnje prolaze pored oštećenja, a više ga ne vide, ono dobija oznaku „verovatno popravljeno“ ([O14](#o14-verovatno-popravljeno-kao-predlog-ne-kao-automatska-promena-statusa)). |

Stranica „Test modela“ (`/detect`) nije deo ovog toka. Na njoj se model proverava na jednoj slici, što je zgodno za demonstraciju.

### 4.2 Šta znače statusi i oznake

| Status | Značenje | Na mapi | Kad ga sledeća vožnja ponovo vidi |
|---|---|---|---|
| novo | Sistem ga je našao, a niko ga još nije obradio | da | pripaja se, ocena se ažurira; tada može da dobije automatsku prijavu |
| prijavljeno | Postoji prijava (automatska ili ručna) | da, sa plavim prstenom | pripaja se |
| u popravci | Ekipa je poslata | da | pripaja se |
| popravljeno | Dispečer je potvrdio popravku | samo uz filter | ne pripaja se: ako se rupa ponovo otvori, nastaje novo oštećenje |
| odbačeno | Lažna detekcija | samo uz filter | pripaja se, da se ista lažna detekcija ne bi vraćala na mapu posle svake vožnje |

Sve statuse menja dispečer. Izuzetak je prelaz „novo“ → „prijavljeno“ pri automatskoj prijavi.

| Oznaka | Značenje |
|---|---|
| Boja markera | Nivo ozbiljnosti: niska (< 35), srednja (35–65), visoka (> 65) |
| Potvrđeno udarom | Akcelerometar je osetio udar tamo gde je kamera videla oštećenje ([O3](#o3-potvrda-udarom-kamera-vidi-unapred-akcelerometar-oseti-kasnije)) |
| Automatski prijavljeno | Prijavu je napravio sistem, jer je oštećenje novo, ozbiljno (ocena ≥ 65) i potvrđeno udarom ili sa bar 2 vožnje |
| Ručna prijava | Prijavu je napravio dispečer klikom. Šablon i tekst su isti; razlikuje se samo završna rečenica („automatski generisao“ / „generisao“) |
| Verovatno popravljeno | Dve uzastopne vožnje su prošle pored oštećenja, a nijedna ga nije videla. To je samo predlog; status menja dispečer |

### 4.3 Kako bi izgledao pravi proizvod

MVP pokazuje AI deo: od snimka do rangirane liste i gotove prijave. Za stvarnu upotrebu u gradu nedostaju nalozi, uloge, stvarno slanje prijava i server.

| Uloga | Ko | Šta može |
|---|---|---|
| Vozač | Službena i komunalna vozila, gradski prevoz, taksi ili dostava po dogovoru, volonteri | Samo da snima i otprema (ili to umesto njega radi namenska kamera u vozilu); vidi svoje vožnje |
| Dispečer | Služba održavanja puteva | Sve nad oštećenjima: odbacivanje, prijave, statusi, dodela ekipi |
| Ekipa ili izvođač | Ljudi na terenu | Vidi naloge koji su joj dodeljeni; označava „popravljeno“ uz fotografiju posle popravke |
| Rukovodilac | Uprava, grad | Pregled, statistika po opštinama i mesecima, podešavanje pragova za automatsku prijavu |
| Građanin | Javnost | Javna mapa samo za čitanje, bez fotografija; prijava rupe fotografijom |
| Administrator | IT | Nalozi, uloge i uređaji |

Šta bi se još promenilo u odnosu na MVP:
- **Prijavljivanje i prava:**
  - zaposleni se prijavljuju gradskim nalogom (SSO);
  - svaki zahtev na serveru proverava ulogu;
  - telefon vozača se jednom upari sa nalogom preko QR koda, da se u vozilu ne kuca lozinka;
  - beleži se ko je i kada promenio status.
- **Snimanje:**
  - **namenske kamere na službenim vozilima grada** umesto kamere telefona, na primer na vozilima komunalnih službi i čistoće i na drugim javnim vozilima:
    - kamera je trajno ugrađena, sa napajanjem iz vozila, i snima čim vozilo krene; vozač ništa ne radi;
    - GPS i akcelerometar daje sama kamera (mnoge auto-kamere ih već imaju) ili telefon sa kojim je povezana preko Wi-Fi-ja ili Bluetooth-a; telefon ili modul u vozilu šalje video i telemetriju na server;
    - ugao i visina kamere su uvek isti, pa se razmak „kamera vidi, točak udari“ podesi jednom po vozilu, a hauba ne ulazi u kadar;
    - komunalna vozila svakodnevno prolaze iste ulice, pa se nova oštećenja brzo otkrivaju, a „verovatno popravljeno“ brzo potvrđuje;
    - server se ne menja: vožnja je i dalje par video + telemetrija u istom formatu, bez obzira na to da li dolazi sa telefona ili sa kamere;
  - aplikacija na telefonu sama počinje da snima kad vozilo krene;
  - detekcija radi na telefonu, pa se šalju samo nalazi sa isečcima, a ne ceo video;
  - podaci se šalju u delovima, pa prekid veze ne gubi vožnju.
- **Prijave:**
  - sistem ih šalje sam, kao radni nalog u sistemu službe ili mejl sektoru zaduženom za tu opštinu, i čuva broj predmeta;
  - petlja se zatvara: izvođač označi „popravljeno“, a sledeće vožnje to potvrde („verovatno popravljeno“ postaje dokaz).
- **Infrastruktura:**
  - aplikacija radi na serveru umesto preko ngrok-a;
  - PostgreSQL sa PostGIS-om umesto SQLite-a;
  - red poslova i server sa grafičkom karticom, da se više vožnji obrađuje istovremeno.
- **Privatnost:**
  - pre čuvanja se zamagljuju lica i registarske tablice;
  - video se briše posle obrade, a čuvaju se samo isečci oštećenja;
  - sve je u skladu sa Zakonom o zaštiti podataka o ličnosti.
- **Model:**
  - dotreniranje na anotiranim snimcima iz Niša;
  - odluke dispečera („odbačeno“, „popravljeno“) postaju nove oznake za sledeći trening.

---

## 5. Tehnologije i zašto

| Sloj | Izbor | Zašto | Razmatrane alternative |
|---|---|---|---|
| Backend | **Python + FastAPI** | ML ekosistem je u Python-u; FastAPI daje automatsku validaciju i Swagger dokumentaciju (`/docs`), što olakšava paralelan rad FE i BE | Flask (bez validacije i dokumentacije „iz kutije“), Django (pretežak za MVP) |
| Baza | **SQLite + SQLModel** | Nula instalacije, jedan fajl, dovoljno za stotine oštećenja; SQLModel = Pydantic + SQLAlchemy u jednom | PostgreSQL + PostGIS (prostorni upiti su lepši, ali traže server; rastojanja računamo haversine formulom u Python-u) |
| Pozadinska obrada | **FastAPI BackgroundTasks** | Bez dodatnih servisa; jedna vožnja se obrađuje za minut-dva | Celery + Redis (potrebni tek kad ima više korisnika istovremeno) |
| Detekcija | **Ultralytics YOLO (nano)** | Brz i na CPU-u, jednostavan trening i evaluacija, dobar transfer learning | Faster R-CNN (sporiji, složeniji trening), YOLO-seg (RDD2022 nema maske) |
| Video | **OpenCV** | Standard za čitanje kadrova i crtanje okvira | – |
| Prijave | **Python šablon** | Deterministično, testabilno, bez troška i bez interneta | LLM (Claude, lokalni LLM): vidi O6 |
| Geokodiranje | **Nominatim (OpenStreetMap)** | Besplatno, bez ključa, daje ulicu, opštinu i tip puta | Google Geocoding (traži ključ i plaća se) |
| Frontend | **React + Vite + TypeScript** | Brz razvoj; TS hvata neslaganja sa API ugovorom pri kompajliranju | Vue, čist JS |
| Mapa | **Leaflet + OSM pločice** | Besplatno, bez ključa, dovoljno za markere i rute | Google Maps, Mapbox (ključ, limiti) |
| Snimanje telefonom | **Browser API-ji** (`getUserMedia`, `MediaRecorder`, `Geolocation`, `DeviceMotionEvent`) + PWA manifest | Isti React kod, bez instalacije; video i senzori dele isti sat | Nativna aplikacija (vidi O1) |
| Pristup sa telefona | **ngrok** (HTTPS tunel do našeg računara) | Browser daje kameru i senzore samo preko HTTPS-a; bez servera i deploy-a | Deploy na server, lokalni HTTPS (vidi O10); rezerva `cloudflared` |

Spisak svih zavisnosti sa jednom rečenicom „zašto“ dopisuje se ovde kad se doda nova:

| Paket | Zašto |
|---|---|
| `react`, `react-dom` (18) | UI biblioteka; verzija 18 jer je `react-leaflet` 4 (mapa) vezan za nju |
| `react-router` (7) | Rute stranica (`/`, `/trips`, `/damages/:id`, ...). Uzeta je v7 umesto v6 jer `npm audit` za v6 prijavljuje poznate ranjivosti; API koji koristimo je isti, a v7 radi i sa React-om 18 |
| `vite`, `@vitejs/plugin-react` (dev) | Dev server sa proxy-jem ka BE-u i build; brži i jednostavniji od webpack-a |
| `leaflet`, `react-leaflet` (4) | Mapa sa OpenStreetMap pločicama bez API ključa; `react-leaflet` 4 je poslednja verzija za React 18 |
| `typescript`, `@types/react`, `@types/react-dom`, `@types/node`, `@types/leaflet` (dev) | Provera tipova pri build-u; tipovi API-ja se pišu 1:1 po ugovoru, pa se neslaganje sa BE-om vidi pri kompajliranju |
| `fastapi` | Web okvir za REST API; validacija ulaza i automatska dokumentacija (`/docs`) |
| `uvicorn` | ASGI server koji pokreće FastAPI aplikaciju |
| `pydantic-settings` | Čita podešavanja iz env promenljivih i `backend/.env` u tipizovan objekat, pa su svi parametri na jednom mestu |
| `sqlmodel` | Tabele baze kao Python klase (SQLAlchemy + Pydantic u jednom), SQLite bez servera |
| `opencv-python-headless` | Čitanje kadrova iz videa, crtanje okvira, čuvanje isečaka; „headless“ ne traži grafičke sistemske biblioteke |
| `python-multipart` | FastAPI ga traži za prijem fajlova (`multipart/form-data`) pri otpremanju vožnje |
| `numpy` | Obrada signala akcelerometra (pokretna medijana, traženje pikova) brzo i u par linija |
| `pytest` | Testovi backend-a i AI logike |
| `httpx2` | Potreban FastAPI/Starlette `TestClient`-u za testove API-ja (nova Starlette verzija ga traži umesto starog `httpx`); koristi ga i `tools.smoke` za pozive ka serveru, i geokodiranje za pozive Nominatim-u |
| `tzdata` | Baza vremenskih zona za datume u tekstu prijave (lokalno vreme Niša, sa letnjim računanjem vremena); Linux je ima u sistemu, Windows nema |
| `ultralytics` (`ml/` i `requirements-yolo.txt`) | Trening, evaluacija (mAP, matrica konfuzije) i inferencija YOLO modela; povlači PyTorch. Na serveru je opciona (samo za `DETECTOR=yolo`), sa CPU verzijom PyTorch-a (~10× manja od podrazumevane CUDA verzije na Linux-u), da rad u mock režimu i testovi ne traže preuzimanje od par GB |
| `pillow`, `matplotlib` (samo `ml/`) | Smanjivanje velikih slika pri pripremi skupa i grafik statistike skupa; obe već dolaze uz Ultralytics |

---

## 6. Skupovi podataka

| Skup | Sadržaj | Prednosti | Mane | Odluka |
|---|---|---|---|---|
| **RDD2022** (Road Damage Dataset 2022) | ~47 000 slika iz 6 zemalja (Japan, Indija, Češka, Norveška, SAD, Kina), anotacije: D00 uzdužna, D10 poprečna, D20 mrežasta pukotina, D40 rupa | Velik, javan, standard u literaturi (CRDDC takmičenje), slike iz vozila, kao kod nas | Neujednačen broj primera po klasi (rupa ima najmanje); domen nije Srbija | **Osnovni skup**; koristi se podskup |
| Kaggle/Roboflow pothole skupovi | Stotine do par hiljada slika, samo klasa „rupa“ | Mnogo izraženih rupa | Mali, različit kvalitet, često nisu iz perspektive vozila | Opciono, za dopunu klase D40 |
| **Naši snimci** (Niš ili drugde) | 2 vožnje iste ulice sa nekoliko jasno vidljivih rupa, snimljene preko `/record` | Pravi uslovi + prava telemetrija; pokazuje da ceo lanac radi | Mali uzorak; ručno popisivanje oštećenja (`ground_truth.json`) | **Test skup za MVP** (O9); ne ulazi u trening |

### 6.1 Analiza RDD2022

Preuzet je ceo skup (13,3 GB, figshare). Licenca slika je **CC BY-SA 4.0** (zvanični GitHub autora). Oznake postoje samo za `train` deo svake zemlje; zvanične test slike (takmičenje CRDDC'2022) nemaju oznake, pa svoj val i test pravimo iz `train` dela.

| Zemlja | Slike | Sa oštećenjem | D00 uzdužna | D10 poprečna | D20 mrežasta | D40 rupa | Ostale oznake (ne koristimo) |
|---|---|---|---|---|---|---|---|
| China_Drone | 2401 | 1919 | 1426 | 1263 | 293 | 86 | Repair 769, Block crack 3 |
| China_MotorBike | 1977 | 1934 | 2678 | 1096 | 641 | 235 | Repair 277 |
| Czech | 2829 | 1072 | 988 | 399 | 161 | 197 | – |
| India | 7706 | 3223 | 1555 | 68 | 2021 | 3187 | D44 1062, D01 179, D43 57, D11 45, D50 28 |
| Japan | 10506 | 7900 | 4049 | 3979 | 6199 | 2243 | D44 3995, D50 3553, D43 736 |
| Norway | 8161 | 2914 | 8570 | 1730 | 468 | 461 | – |
| United_States | 4805 | 4805 | 6750 | 3295 | 834 | 135 | – |
| **Ukupno** | **38385** | **23767** | **26016** | **11830** | **10617** | **6544** | |

![RDD2022 po zemlji i klasi](backend/ml/rdd2022_stats.png)

Zapažanja:
- **Rupa (D40) ima najmanje** (6 544 instance, 4× manje od D00), a skoro polovina je iz Indije. Bez Indije model bi video malo rupa, a rupe su nam najvažnija klasa.
- Slike su različitih dimenzija: 600×600 (Japan, Češka), 720×720 (Indija), 512×512 (Kina), 640×640 (SAD), a norveške su ~4000×2000. Norveške smanjujemo na 1280 px po dužoj strani.
- U Češkoj (62 %), Norveškoj (64 %) i Indiji (58 %) većina slika nema nijedno oštećenje.
- Kina ima snimke iz drona i sa motocikla, a SAD slike iz Google Street View-a; perspektiva se razlikuje od telefona na šoferšajbni.

### 6.2 Izabrani podskup

- **Zemlje:** Češka i Norveška (evropski putevi, najsličniji našim), Japan (najveći i najujednačeniji deo) i Indija (najviše rupa). Kina i SAD su izostavljene zbog drugačije perspektive kamere i malo rupa.
- **Slike:** sve sa bar jednim od 4 oštećenja + 10 % slika bez oštećenja (pozadina, uči model da ne vidi rupu svuda).
- **Podela 80/10/10 po blokovima od 50 uzastopnih slika** (O11), seed 42.

| Deo | Slike | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|
| train | 13 340 | 12 203 | 5 005 | 7 099 | 4 839 |
| val | 1 598 | 1 480 | 572 | 880 | 610 |
| test | 1 681 | 1 479 | 599 | 870 | 639 |
| **ukupno** | **16 619** | | | | |

Skup pravi `backend/ml/prepare_rdd2022.py build` (≈ 1 min, 1,8 GB).

---

## 7. Ključne odluke

Format: **Odluka → Zašto → Alternative → Posledica.**

### O1. Snimanje telefonom preko browser-a, bez nativne aplikacije
- **Odluka:** Telefon snima vožnju na stranici `/record` naše React aplikacije (PWA). Browser API-ji daju kameru (`getUserMedia` + `MediaRecorder`), GPS (`Geolocation`) i akcelerometar (`DeviceMotionEvent`). Na kraju se video i `telemetry.json` šalju na isti endpoint kao kod ručnog otpremanja. Rezerva je običan video + telemetrija koju pravi `simulate_trip.py` duž stvarne ulice.
- **Zašto:** Dobijamo prave senzorske podatke uz video, a ne trošimo vreme na mobilni razvoj (Android/iOS projekti, prodavnice, potpisivanje). Video i senzori se beleže u istom browser-u, sa istim satom, pa je sinhronizacija tačna bez ikakvog podešavanja. Isti kod radi na Android-u i iPhone-u.
- **Alternative:** Nativna Android aplikacija ili React Native (mogu da snimaju u pozadini, ali je to višestruko više posla); samo simulacija (bez pravih senzora, pa je potvrda udarom „izmišljena“).
- **Posledica:** Ekran mora biti upaljen, a stranica u prvom planu dok se snima. Browser traži HTTPS, a to rešava ngrok (O10). AI deo ne zavisi od toga odakle podaci dolaze.

### O2. YOLO „nano“ kao detektor
- **Odluka:** Ultralytics YOLO (`yolo11n` ili `yolov8n`), fine-tune na RDD2022.
- **Zašto:** Jednostepeni detektor je dovoljno tačan za ovaj zadatak i radi na CPU-u (~50–150 ms po kadru). Ultralytics daje trening, evaluaciju (mAP, matrica konfuzije) i inferenciju u nekoliko linija. Nano varijanta je mala (~6 MB) i može u git.
- **Alternative:** Faster R-CNN (bolji za sitne objekte, ali sporiji i složeniji); veće YOLO varijante (s/m: tačnije, ali sporije na CPU-u); segmentacija (bolja procena površine, ali RDD2022 nema maske).
- **Posledica:** Veličinu oštećenja procenjujemo preko površine okvira (`area_ratio`), što je gruba, ali dovoljna aproksimacija. _(Dopuniti: n vs s, rezultati.)_

### O3. Potvrda udarom: „kamera vidi unapred, akcelerometar oseti kasnije“
- **Odluka:** Detekcija u trenutku `t` traži udar u prozoru `[t, t+3 s]`, najbliži procenjenom trenutku prelaska `t + 8 m / brzina`. Udar se traži na **intenzitetu** ubrzanja (`√(x²+y²+z²)`) umanjenom za pokretnu medijanu.
- **Zašto:** Rupa se u kadru vidi pre nego što točak naiđe na nju. Kad bi se udar tražio u istom trenutku kao detekcija, potvrde bi se promašivale. Intenzitet ne zavisi od toga kako je telefon okrenut u držaču, a medijana uklanja gravitaciju i spore promene (kočenje, krivine).
- **Alternative:** Projekcija na vertikalnu osu (traži kalibraciju orijentacije); ML klasifikator nad prozorima signala (treba označene podatke, a nemamo ih).
- **Posledica:** Lokacija potvrđenog nalaza je tačnija (mesto udara). Nepotvrđeni nalazi se ne bacaju, ali dobijaju nižu ocenu. Pukotine retko daju udar, i to je očekivano.

### O4. Inkrementalno klasterovanje umesto DBSCAN-a
- **Odluka:** Svaka nova detekcija se pripaja najbližem postojećem oštećenju iste grupe u krugu od 10 m, a ako takvog nema, otvara novo.
- **Zašto:** Podaci stižu vožnju po vožnju, a oštećenja imaju **stabilne ID-jeve** za koje se vezuju status i prijava. DBSCAN bi se morao pokretati nad svim tačkama posle svake vožnje, pa bi se klasteri mogli spojiti ili raspasti i ID-jevi bi se menjali. Naš pristup je O(n) po detekciji i lako se objašnjava.
- **Alternative:** DBSCAN/HDBSCAN nad svim detekcijama (bolje za grupnu analizu, ali bez stabilnih ID-jeva); mrežne ćelije (geohash), koje lome klaster na granici ćelije.
- **Posledica:** Rezultat zavisi od redosleda vožnji, što je za MVP prihvatljivo. Rupa i pukotina na istom mestu ostaju odvojena oštećenja.

### O5. Ocena ozbiljnosti pravilima, ne naučenim modelom
- **Odluka:** Ozbiljnost je ponderisana suma četiri normalizovana signala (vrsta, veličina, udar, broj potvrda). Prioritet je ozbiljnost pomnožena faktorom tipa puta. Formule su u ARCHITECTURE.md §8.
- **Važno:** YOLO model se **koristi**. On odgovara na pitanje *„da li ovde postoji oštećenje, koje vrste i koliko je veliko na slici“*. Formula odgovara na drugo pitanje, *„koliko je to oštećenje hitno“*, i kao ulaz koristi izlaz YOLO-a (klasu i veličinu okvira), plus udar sa akcelerometra i broj vožnji.
- **Primer:** udarna rupa, okvir zauzima 3 % kadra, udar 7,9 m/s², viđena u 2 vožnje:
  `100 × (0,35·1,0 + 0,30·0,6 + 0,25·0,7 + 0,10·0,33) ≈ 74` → **visoka**. Na bulevaru je prioritet 74, a u sporednoj ulici ≈ 61.
  Uzdužna pukotina, okvir 2 % kadra, bez udara, 1 vožnja: `100 × (0,35·0,4 + 0,30·0,4) = 26` → **niska**.
- **Zašto:** Nemamo označene podatke o „stvarnoj ozbiljnosti“, pa nemamo na čemu da treniramo. Pravila su transparentna: na odbrani se tačno može reći zašto je neka rupa na prvom mestu. Težine su na jednom mestu i lako se podešavaju.
- **Alternative:** Regresioni model (nema labela); fuzzy logika (izražajnija, ali teža za objašnjenje bez dobitka u MVP-u).
- **Posledica:** Težine su ekspertska procena; kalibracija i primeri se upisuju u §8.

### O6. Prijava po šablonu, bez LLM-a
- **Odluka:** Tekst prijave pravi fiksni šablon popunjen podacima o oštećenju. Sistem prijavu pravi **sam** kad je oštećenje ozbiljno (ocena ≥ 65) i potvrđeno (udar ili bar 2 vožnje), a dispečer je može napraviti i ručno. Pitanja o stanju ulica na prirodnom jeziku (LLM asistent) nisu deo MVP-a, jer mapa sa filterima i lista prioriteta već odgovaraju na to.
- **Zašto:** Službeni dopis ionako ima fiksnu formu. LLM bi samo prepričavao iste podatke, uz rizik da nešto izmisli. Šablon je determinističan (isti ulaz → isti tekst), lako se testira, ne košta ništa i radi bez interneta. „Inteligentni“ deo je **odluka kada prijaviti**, a ona zavisi od ocene ozbiljnosti i nezavisne potvrde, ne od lepog teksta.
- **Alternative:** LLM (npr. Claude) za tekst prijave: prirodniji jezik, ali trošak, ključ, nedeterminizam i rizik od izmišljanja. LLM asistent sa pitanjima tipa „Koje ulice na Paliluli imaju najviše oštećenja?“: koristan kad podataka bude mnogo i kad sistem koriste ljudi koji ne žele da filtriraju mapu.
- **Posledica:** Manje posla i manje zavisnosti u MVP-u. LLM asistent je naveden u [daljem radu](#11-ograničenja-i-dalji-rad) kao prirodan sledeći korak.

### O7. Mock režimi za sve spoljne zavisnosti
- **Odluka:** Detektor i geokoder imaju mock varijantu koja se bira env promenljivom.
- **Zašto:** FE može da se razvija bez modela; testovi su deterministički; demo radi i ako zakaže internet.
- **Posledica:** Na odbrani se uvek može pokazati ceo tok, a pravi model i geokodiranje se uključuju kad su dostupni.

### O8. Jedan repozitorijum, ugovor u markdown-u
- **Odluka:** FE i BE su u istom repou; ugovor između njih je ARCHITECTURE.md, a ne generisani OpenAPI klijent.
- **Zašto:** Dve osobe, mali API; markdown se čita lakše od OpenAPI specifikacije, a FastAPI svakako daje `/docs` za proveru.
- **Alternative:** Generisanje TS tipova iz OpenAPI-ja (korisno tek kad API naraste).

### O9. Trening na RDD2022, test na našim snimcima
- **Odluka:** Model se trenira (dotrenira) na RDD2022, a MVP se proverava na 2 naše vožnje iste ulice (Niš ili drugde) sa nekoliko jasno vidljivih rupa, snimljene preko `/record`. Za svaku vožnju postoji ručno napravljen spisak oštećenja (`ground_truth.json`), pa sistem sam računa precision i recall. Kadrovi iz test vožnji ne ulaze u trening, jer bi model tada na testu „prepoznavao“ slike koje je već video i rezultat bi bio previše dobar.
- **Zašto:** Cilj MVP-a je da pokaže da ceo lanac (kamera → model → senzori → mapa) radi u stvarnoj vožnji, a ne samo na slikama iz Japana i Norveške. Opšta tačnost modela se meri na RDD2022 test skupu (§8.1), a naši snimci su studija slučaja. Isti snimci i isti ground truth daju ponovljivu proveru posle svake izmene (`tools/smoke.py`).
- **Alternative:** Javni dashcam snimci sa interneta (nisu naš domen, nema telemetrije, nejasna licenca); veći broj sopstvenih snimaka (više rada na anotaciji nego što MVP traži).
- **Posledica:** Mali uzorak, pa se rezultati ne predstavljaju kao opšta tačnost. Poređenje sa ground truth-om se radi po vremenu u videu, a ne po GPS-u, pa radi i kad je telemetrija simulirana.

### O10. ngrok umesto deploy-a za pristup sa telefona
- **Odluka:** Aplikacija radi na našem računaru, a telefon joj pristupa preko ngrok HTTPS linka (`ngrok http 5173`).
- **Zašto:** Kamera, GPS i senzori u browser-u rade samo preko HTTPS-a. ngrok to daje jednom komandom, bez servera, domena i sertifikata. Snimak stiže direktno u našu lokalnu bazu. Za MVP koji koriste 2–3 osobe to je dovoljno.
- **Alternative:** Deploy na hosting (Render, Railway, VPS): javni link 24/7, ali treba podesiti server, skladište za video i bazu, a besplatni planovi su spori za YOLO na CPU-u. Lokalni HTTPS sa samopotpisanim sertifikatom: telefon mora biti na istoj Wi-Fi mreži i prikazuje upozorenja. Cloudflare quick tunnel (`cloudflared`): radi isto i ostaje kao rezerva.
- **Posledica:** Računar mora biti upaljen dok se snima. Link je javan dok ngrok radi, pa se gasi posle snimanja. Za stvarnu upotrebu sledeći korak je deploy (dalji rad).
- **Postavka u timu:** BE (sa YOLO obradom) radi na jačem laptopu, a FE i `/record` na drugom. Telefon vidi samo FE (jedan ngrok tunel), a Vite proxy prosleđuje zahteve BE laptopu preko lokalne mreže. Ako laptopovi nisu u istoj mreži, BE dobija drugi tunel na nalogu drugog člana, jer besplatan ngrok dozvoljava jednog agenta po nalogu. Uputstvo je u AGENTS.md §4.6.

### O11. Podela skupa po blokovima uzastopnih slika
- **Odluka:** Train/val/test (80/10/10) se ne deli po pojedinačnim slikama, nego po blokovima od 50 uzastopnih slika iste zemlje; ceo blok ide u isti deo.
- **Zašto:** RDD2022 slike su kadrovi iz vožnji, pa su susedne slike skoro iste (isti put, isto oštećenje, pomereno par metara). Nasumična podela bi stavila gotovo isti kadar i u train i u test, i model bi na testu „prepoznavao“ već viđeno, pa bi mAP bio previše dobar.
- **Alternative:** Nasumična podela (jednostavnija, ali optimistična procena); podela po zemljama (test na neviđenoj zemlji je najstroži, ali bismo izgubili deo podataka za trening).
- **Posledica:** mAP na našem test delu je pošteniji. Blok od 50 je procena; tačne granice vožnji u RDD2022 nisu označene.

### O12. Trening na Colab-u ili na računaru sa grafičkom, ista skripta
- **Odluka:** Logika treninga je u `ml/train.py`; Colab notebook samo preuzima skup i poziva skriptu.
- **Zašto:** Na CPU-u jedna epoha punog skupa traje ~30 min (izmereno na mini-skupu), pa je potreban GPU. Besplatni Colab GPU je prvi izbor, ali nije garantovan (05.12.2026. Colab nije mogao da dodeli GPU: „No backend with GPU available“). Rezerva je Nikolin računar sa AMD Radeon RX 6800 XT (16 GB) pod Linux-om, preko ROCm verzije PyTorch-a; skripta je ista, samo se drugačije instalira PyTorch (`ml/README.md`, opcija C).
- **Posledica:** Rezultat ne zavisi od toga gde je trening rađen; `test_metrics.json` ima isti format.
- **Napomena:** Pored `yolo11n` dostupan je i noviji `yolo26n` (Ultralytics 8.4), koji se reklamira kao brži na CPU-u; može se uporediti u E2 promenom `--model`.

### O13. Telemetrija sa telefona: ponavljanje poslednje GPS pozicije kad telefon stoji
- **Odluka:** Stranica za snimanje beleži svaku GPS poziciju koju javi telefon, sa vremenom od početka videa. Pored toga, na startu upisuje poslednju poznatu poziciju (`t = 0`), a ako 2 s ne stigne nova, ponavlja poslednju.
- **Zašto:** Neki telefoni (naročito iPhone) javljaju poziciju samo kad se promeni. Telefon koji stoji ili se sporo kreće (demo u hodniku, čekanje na semaforu) tako bi imao 0–1 tačku, a server traži bar 2. Ponovljena pozicija je tačna, jer se telefon nije pomerio.
- **Alternative:** Uzorkovanje poslednje pozicije svake sekunde i tokom vožnje: daje ravnomernih 1 Hz, ali uvodi kašnjenje do 1 s (≈ 10 m pri 36 km/h, koliko i radijus klastera). Zato se ponavljanje uključuje tek posle 2 s bez nove pozicije, a tokom vožnje telefon ionako javlja ~1 Hz.
- **Posledica:** U vožnji se ništa ne menja. Kad vozilo stoji, BE iz ponovljenih pozicija računa brzinu 0 i preskače kadrove (`MIN_SPEED_MPS`), što je i željeno ponašanje.

### O14. „Verovatno popravljeno“ kao predlog, ne kao automatska promena statusa
- **Odluka:** Za svaki obrađen kadar pamti se tačka ~8 m ispred vozila (gde kamera gleda). Aktivno oštećenje na ≤ 10 m od takve tačke, koje ta vožnja nije videla, dobija jedan promašaj; kad ga vožnja vidi, brojač se vraća na 0. Posle **2 uzastopna** promašaja oštećenje je „verovatno popravljeno“ (oznaka i filter), a dispečer odlučuje da li ga označava kao popravljeno.
- **Zašto:** Sistem inače samo dodaje oštećenja, pa bi mapa vremenom imala i odavno popravljene rupe. Vožnje koje prolaze istom ulicom već sadrže informaciju da rupe više nema; treba je samo iskoristiti.
- **Alternative:** Automatski status `fixed` posle N promašaja: odbačeno, jer model propušta i stvarna oštećenja (u međuproveri recall je bio 15 %, a i konačni model će propuštati senke, auto ispred, mokar asfalt), pa bi stvarne rupe nestajale sa mape. Jedan promašaj kao dovoljan: isti razlog. Poređenje po celoj ruti vožnje, bez obzira na to da li je kamera gledala u to mesto: odbačeno, jer se kadrovi preskaču kad vozilo stoji.
- **Ograničenje:** Kamera gleda samo napred. Na širokom bulevaru vožnja u suprotnom smeru prolazi na > 10 m i ne računa se, ali kod uske ulice bi se vožnja u suprotnom smeru računala kao promašaj iako kamera možda ne vidi drugu traku. Zato je prag 2, a ne 1.

_(Nove odluke dodavati kao O15, O16, ...)_

---

## 8. Eksperimenti i rezultati

### 8.1 Model za detekciju

| Eksperiment | Podaci (train/val/test) | Model | Epohe | mAP50 | mAP50-95 | P | R | Napomena |
|---|---|---|---|---|---|---|---|---|
| E1 – bazni | 13 340 / 1 598 / 1 681 (§6.2) | yolo11n | 30 | 0,441 | 0,204 | 0,540 | 0,422 | test podela; Colab GPU, 1 h 53 min; val mAP50 je još rastao u poslednjim epohama (0,445 → 0,459 od 25. do 30.) |
| E2 – konačni | _TBD_ | | | | | | | |
| E3 – + Niš kadrovi | _TBD_ | | | | | | | opciono |

Po klasi, na test podeli (P i R pri pragu pouzdanosti koji Ultralytics bira za najbolji F1):

| Klasa | E1 P | E1 R | E1 mAP50 | E2 P | E2 R | E2 mAP50 |
|---|---|---|---|---|---|---|
| D00 uzdužna | 0,536 | 0,337 | 0,368 | | | |
| D10 poprečna | 0,498 | 0,322 | 0,346 | | | |
| D20 mrežasta | 0,604 | 0,603 | 0,627 | | | |
| D40 rupa | 0,521 | 0,426 | 0,421 | | | |

E1: [krive učenja](backend/ml/results/e1-baseline/results.png) · [matrica konfuzije](backend/ml/results/e1-baseline/test_confusion_matrix_normalized.png) · [F1 po pragu](backend/ml/results/e1-baseline/test_f1_curve.png) · [brojevi](backend/ml/results/e1-baseline/test_metrics.json)

**Šta E1 pokazuje:**
- Klase se retko mešaju međusobno (≤ 6 % u matrici konfuzije). Glavna greška je pozadina: model propusti 16 % uzdužnih, 14 % poprečnih i 9 % rupa, a od lažnih detekcija na pozadini 43 % su „uzdužne pukotine“ (ivice, šavovi, senke u pravcu puta).
- Mrežaste pukotine (D20) su najlakše (mAP50 0,63), uzdužne i poprečne najteže (~0,35): tanke su i liče na linije na putu.
- Krive učenja nisu došle do zasićenja (gubitak na validaciji i dalje pada, mAP raste), pa duži trening (E2, 100 epoha) ima smisla.

**Prag pouzdanosti** (sve 1 681 test slike kroz isti adapter kao na serveru, poklapanje okvira IoU ≥ 0,5; [brojevi](backend/ml/results/e1-baseline/threshold_sweep.json)):

| Prag | P ukupno | R ukupno | P rupe | R rupe | Detekcija |
|---|---|---|---|---|---|
| 0,25 | 66 % | 36 % | 63 % | 37 % | 1 969 |
| 0,35 | 75 % | 26 % | 73 % | 27 % | 1 256 |
| 0,50 | 85 % | 14 % | 84 % | 13 % | 597 |

Najbolji F1 je pri pragu 0,22. Podrazumevani prag je spušten sa 0,35 na 0,25 (§8.4).

**Na `dev1`** (dashcam sa Wikimedia-e, primorski put bez vidljivih oštećenja): pri pragu 0,25 model daje 9 detekcija u 3 „poprečne pukotine“, a sve su **ivica haube vozila na dnu kadra**. To je tipična lažna detekcija: vodoravna tamna ivica preko celog donjeg dela kadra liči na poprečnu pukotinu. Za naše snimke: telefon postaviti tako da hauba ne ulazi u kadar (ili dodati filter za samo dno kadra, ako se pokaže potrebnim).

_(Ovde ubaciti 4–6 primera dobrih i loših detekcija sa naših snimaka.)_

**Brzina** (`yolo11n`, slika 640): na Colab GPU-u 3,9 ms po slici; na CPU-u (laptop, AMD Ryzen 7 PRO 7840HS, bez GPU-a) ~20 ms po kadru (22 ms medijana na test podeli sa E1 modelom); vožnja `dev1` (56 s videa, 112 kadrova) obrađena za 4 s, pa 2 min snimka traje ~10 s. Mereno sa COCO težinama iste mreže (brzina ne zavisi od težina). Prvi poziv modela traje ~0,9 s, pa se model „zagreje“ pri pokretanju servera.

### 8.2 Test na našim snimcima iz Niša

| Snimak | Trajanje | Oštećenja u ground truth-u | Režim | TP | FP | FN | Precision | Recall | Auto-prijavljeno (od toga tačno) |
|---|---|---|---|---|---|---|---|---|---|
| snimak 1 | | | yolo, conf 0,35 | | | | | | |
| snimak 2 | | | yolo, conf 0,35 | | | | | | |

_(Ispisuje `tools/smoke.py`. Ispod tabele: primeri tačnih, lažnih i propuštenih detekcija sa slikama i tipične greške: senke, šahtovi, zakrpe, mokar asfalt.)_

### 8.3 Fuzija i klasterovanje
_(Na demo vožnjama: koliko detekcija je potvrđeno udarom; koliko je nastalo oštećenja pre i posle klasterovanja; uticaj `CLUSTER_RADIUS_M` od 5, 10 i 15 m.)_

### 8.4 Kalibracija parametara

| Datum | Parametar | Staro → novo | Razlog / efekat |
|---|---|---|---|
| 05.12.2026. | `DETECTION_CONF` | 0,35 → 0,25 | Na test podeli (E1) recall raste sa 26 % na 36 % (rupe 27 → 37 %), a precision pada sa 75 % na 66 %; najbolji F1 je pri 0,22. U našem sistemu je recall važniji od čiste precision po kadru: rupa se vidi u više uzastopnih kadrova (dovoljno je da je model uhvati u jednom), a automatska prijava ionako traži potvrdu udarom ili drugom vožnjom. Na `dev1` isti broj oštećenja, ali svako u 3–4 kadra umesto 1–2. Proveriti na našim snimcima |

### 8.5 Automatska prijava
_(Na demo vožnjama: koliko oštećenja je prešlo prag i automatski prijavljeno; koliko od njih su stvarna oštećenja, a koliko lažne detekcije; kako se to menja sa `AUTO_REPORT_MIN_SEVERITY` 55/65/75 i sa uslovom potvrde i bez njega. Primer jedne generisane prijave.)_

---

## 9. Testiranje kod korisnika (faza 5)
_(Ispitanici, scenario, rezultati zadataka, SUS skor, citati iz otvorenih odgovora, zaključci i lista poboljšanja.)_

## 10. Povratne informacije sa prezentacije MVP-a (faza 4)

| Ko | Primedba | Šta smo uradili |
|---|---|---|
| | | |

---

## 11. Ograničenja i dalji rad
- **Domen podataka:** model je treniran na putevima drugih zemalja, a na našim ulicama očekuje se pad tačnosti. Rešenje je anotacija lokalnih snimaka.
- **Veličina, ne dubina:** iz jedne kamere procenjujemo površinu, ne dubinu. Udar je delimična zamena.
- **Tačnost GPS-a u telefonu** je 3–10 m, što je isti red veličine kao radijus klastera. Dve bliske rupe se mogu spojiti.
- **Prometnost ulice** je aproksimirana tipom puta iz OSM-a.
- **Vreme obrade:** obrada je naknadna, ne u realnom vremenu. Na telefonu bi model morao da radi lokalno (TFLite/CoreML).
- **Privatnost:** snimci mogu sadržati lica i registarske tablice. Za stvarnu upotrebu potrebno je zamagljivanje pre čuvanja.
- **Dalji rad** (uloge, nalozi i ostalo što treba za pravi proizvod su u [§4.3](#43-kako-bi-izgledao-pravi-proizvod)):
  - **LLM asistent** za pitanja o stanju ulica na prirodnom jeziku („Koje ulice na Paliluli imaju najviše oštećenja?“, „Šta se pogoršalo ovog meseca?“). Model bi kroz *tool use* pozivao iste API funkcije koje koristi mapa, pa ne bi pisao SQL niti izmišljao podatke;
  - stvarno slanje prijava (mejl ili integracija sa sistemom prijava grada) i povratna informacija kad je oštećenje popravljeno;
  - nativna aplikacija koja snima u pozadini i šalje sama, bez ručnog starta; detekcija direktno na telefonu (TFLite/CoreML), pa se šalju samo nalazi, ne ceo video;
  - deploy na server umesto ngrok-a, da bi više vozača moglo da snima istovremeno;
  - segmentacija za tačniju površinu oštećenja.

---

## 12. Pripremljena pitanja za odbranu

| Pitanje | Kratak odgovor |
|---|---|
| Gde je tu AI, a gde obično programiranje? | AI: detekcija (CNN), fuzija senzora i detekcija pikova, klasterovanje, ekspertski sistem za ocenu i odluku o prijavi. Programiranje: API, baza, mapa, šablon prijave. Zašto ocena nije učena objašnjava O5. |
| Zašto YOLO? | O2: brzina na CPU-u, jednostavan transfer learning, standardne metrike. |
| Kako znate da je detekcija tačna? | mAP na test skupu (§8.1), ručna provera na snimcima iz Niša (§8.2) i potvrda udarom kao nezavisan signal (O3). |
| Šta ako vozač zaobiđe rupu? | Nalaz ostaje, ali nepotvrđen i sa nižom ocenom; ako ga druge vožnje vide, ocena raste. |
| Zašto ne DBSCAN? | O4: stabilni ID-jevi i inkrementalni dolazak podataka. |
| Kako se računa prioritet? | ARCHITECTURE.md §8.3–8.4, uz konkretan primer sa mape. |
| Zašto niste koristili LLM? | O6: prijava ima fiksnu formu, a šablon je pouzdaniji i besplatan. LLM asistent je sledeći korak (dalji rad). |
| Šta ako sistem automatski prijavi lažnu detekciju? | Za auto-prijavu je potrebna nezavisna potvrda (udar ili druga vožnja); dispečer može da je označi kao „odbačeno“; §8.5 pokazuje koliko se to dešava. |
| Ko koristi sistem i gde ide prijava? | Dispečer službe održavanja radi u veb aplikaciji, a vozači samo snimaju (§4.1). Prijava je gotov dopis ili radni nalog: dispečer ga kopira i prosledi ekipi ili nadležnom sektoru. Stvarno slanje, nalozi i uloge su u §4.3. |
| Zašto niste pravili mobilnu aplikaciju? | O1: snimamo preko browser-a, koji daje kameru, GPS i akcelerometar bez instalacije; nativna aplikacija bi donela samo snimanje u pozadini, a koštala bi mnogo vremena. |
| Kako telefon pristupa aplikaciji bez servera? | O10: ngrok tunel daje HTTPS link do našeg računara. |

---

## 13. Promene u odnosu na početnu ideju (faza 1)

| Početna ideja | Sada | Zašto |
|---|---|---|
| Mobilna aplikacija za snimanje | Veb stranica `/record` (PWA) preko ngrok-a; simulacija kao rezerva | O1, O10 |
| Detekcija „u realnom vremenu“ | Naknadna obrada otpremljene vožnje | Jednostavnije, a AI deo je isti |
| Prioritet po „prometnosti ulice“ | Tip puta iz OSM-a kao zamena | Nema javnih podataka o saobraćaju za Niš |
| Naziv „Rano Uočavanje…“ | „Uočavanje Putnih oštećenja uz AI“ | Usaglašeno sa prijavom u fazi 1 |
| LLM asistent: prijava + pitanja o stanju ulica | Prijava po šablonu, automatski kad su uslovi ispunjeni; bez asistenta | O6; asistent je u daljem radu |

---

## 14. Dnevnik rada

| Datum | Ko | Šta je urađeno | Napomena |
|---|---|---|---|
| 16.11.2026. | tim | Faza 1 predata: tim, naziv, opis | |
| 05.12.2026. | Jovan (+AI) | Postavljeni AGENTS.md, CLAUDE.md, PLAN.md, ARCHITECTURE.md (ugovor v0.1.0), DESCRIPTION.md | Odluke O1–O8 |
| 05.12.2026. | Jovan (+AI) | LLM izbačen iz MVP-a; prijava po šablonu sa automatskim okidanjem (ugovor v0.2.0) | O6 izmenjena |
| 05.12.2026. | Jovan (+AI) | Test samo na 2 naša snimka iz Niša + `ground_truth.json` i `tools/smoke.py`; AGENTS.md dobio sekciju za pokretanje i validaciju | O9 |
| 05.12.2026. | Jovan (+AI) | Snimanje telefonom (`/record`, PWA + ngrok) prešlo iz opcionog u plan (Sprint 3); Linux komande u AGENTS.md; pojašnjeno da je dotreniranje na RDD2022 osnova, a test snimci ne ulaze u trening (ugovor v0.3.0) | O1 izmenjena, O9 izmenjena, nova O10 |
| 05.12.2026. | Jovan (+AI) | Postavka sa dva laptopa (BE na jednom, FE + ngrok na drugom), `BACKEND_URL` za Vite proxy (ugovor v0.3.1) | dopuna O10 |
| 05.12.2026. | Jovan (+AI) | Pravila za kratke izveštaje po fazama (`reports/faza-N.md`, 2–4 strane, na zahtev) u AGENTS.md §10 | |
| 05.12.2026. | Jovan (+AI) | Razvojni vs. finalni repo: `.gitattributes` (export-ignore za razvojne fajlove), tagovi po sprintu/fazi, README pisan za finalni repo | AGENTS.md §8.1 |
| 05.12.2026. | Jovan (+AI) | Faza 2, FE: inicijalizovan `frontend/` (Vite 8 + React 18 + TS, react-router 7), Vite proxy `/api` i `/media` ka `BACKEND_URL` (sa podrškom za ngrok); skica ekrana za izveštaj | react-router 7 umesto 6 zbog ranjivosti u v6 |
| 05.12.2026. | Jovan (+AI) | Faza 3, FE: layout sa navigacijom (Mapa, Vožnje, Detekcija, Snimanje) i praznim stranicama za sve rute, Leaflet mapa Niša sa OSM pločicama, TS tipovi API-ja po ugovoru 0.3.1 | Navigacija staje i na ekran telefona |
| 05.12.2026. | Nikola (+AI) | Kostur backend-a: FastAPI, `GET /api/health`, podešavanja iz `.env`, `.gitignore`, prvi test | Faza 2, BE |
| 05.12.2026. | Nikola (+AI) | Simulator telemetrije (`simulate_trip.py`), ruta Bulevar Nemanjića (OSM), razvojna vožnja `dev1`: dashcam video sa Wikimedia Commons (CC BY-SA 4.0) + simulirana telemetrija i ground truth | Faza 3, BE; `dev1` služi samo za proveru toka, ne za tačnost |
| 05.12.2026. | Nikola (+AI) | Preuzet RDD2022 i analiziran (tabela i grafik po zemlji i klasi, licenca CC BY-SA 4.0); `prepare_rdd2022.py` (XML → YOLO, podskup CZ+NO+JP+IN, podela po blokovima), `train.py` i Colab notebook; tok treninga proveren lokalno na CPU-u (mini-skup, 2 epohe, brojevi nisu značajni) | Faza 3, ML; O11, O12. Bazni trening (E1) na GPU-u još nije pokrenut |
| 05.12.2026. | Nikola (+AI) | Colab nije dodelio besplatan GPU; dodato uputstvo za trening na AMD kartici (RX 6800 XT, Linux, ROCm) i opcija `--no-amp` u `train.py` | O12 dopunjena; E1 se trenira na Colab-u ili na AMD računaru |
| 05.12.2026. | Jovan (+AI) | Izveštaji za profesora: `reports/faza-2.md` (problem, korisnici, funkcionalnosti, skica ekrana, van opsega) i `reports/faza-3.md` (korigovana faza 2, tehnologije, AI biblioteke, analiza i podskup RDD2022, licence) | Brojevi samo iz §6; mAP nije naveden jer E1 još nije treniran |
| 05.12.2026. | Jovan (+AI) | Sprint 1, FE: mapa sa markerima obojenim po ozbiljnosti i popup-om, lista prioriteta (klik centrira mapu i otvara popup), filteri (vrsta, ozbiljnost, status, samo potvrđeno), kartice sa statistikom, srpski nazivi enum vrednosti | Provereno nad lažnim API-jem po ugovoru, jer BE endpointi Sprinta 1 još ne postoje. Filteri su padajuće liste (npr. „Sve pukotine“, „Aktivna“), a ne višestruki izbor, jer je tako jednostavnije za dispečera |
| 05.12.2026. | Jovan (+AI) | Sprint 2, FE: vožnje (otpremanje videa i telemetrije sa progresom, lista sa osvežavanjem na 2 s dok traje obrada, prikaz greške), detalj vožnje (ruta, detekcije na mapi, potvrđene puni krug, nepotvrđene prazan; tabela detekcija; statistika), detalj oštećenja (kadar, podaci, mala mapa, istorija detekcija, promena statusa) | Upload ide preko `XMLHttpRequest`, jer `fetch` ne javlja napredak slanja. Provereno nad lažnim API-jem po ugovoru |
| 05.12.2026. | Jovan (+AI) | Sprint 3, FE: stranica `/record` za telefon (preko celog ekrana, bez gornje trake): dozvole (uključujući iOS senzore pokreta), pregled kamere, status GPS-a i akcelerometra, snimanje sa brojačem i indikatorom „udar!“, wake lock, pregled snimka, naziv, otpremanje sa progresom i prelazak na vožnju; „Sačuvaj na telefon“ ako upload ne uspe; PWA manifest sa ikonicama | Ceo tok proveren u headless Edge-u: lažna kamera, emuliran GPS, sintetički akcelerometar 50 Hz; telemetrija v1 ispravna, video 1280×720. Edge za `video/mp4` snima VP9 kodek (napomena za BE u PLAN-u). O13. Test na pravom telefonu još nije urađen |
| 05.12.2026. | Nikola (+AI) | AI logika kao čiste funkcije sa testovima: telemetrija i udari (`sensors.py`), fuzija (`fusion.py`), klasterovanje (`clustering.py`), ozbiljnost i prioritet (`scoring.py`); svi parametri u `config.py` | Sprint 2, [ML]; primeri iz O5 su testovi (73,8 i 26) |
| 05.12.2026. | Nikola (+AI) | Sprint 1 BE: baza (SQLite/SQLModel), `GET/PATCH /api/damages`, `GET /api/stats`, `/media/frames`, CORS; `tools.seed` (40 oštećenja na 12 stvarnih ulica Niša iz OSM-a, 3 demo vožnje, sintetičke slike); ugovor 0.3.4 | Javno se služe samo isečci kadrova, ne baza ni video |
| 05.12.2026. | Nikola (+AI) | Sprint 2 BE: `POST/GET /api/trips`, detekcije vožnje, `MockDetector`, `pipeline.process_trip` (kadrovi → detekcija → fuzija → klasterovanje → bodovanje), `tools.smoke`. Provera na `dev1` (mock): 4/4 simulirane rupe nađene i potvrđene udarom, lažne su samo nasumične pukotine mock-a; ista vožnja drugi put → iste rupe dobijaju `trips_count` 2 i +3,3 poena ozbiljnosti, bez duplikata; 56 s videa obrađeno za 2 s | Brojevi iz mock režima ne govore ništa o tačnosti modela, samo da tok radi |
| 05.12.2026. | Nikola (+AI) | Sprint 3 BE: `.webm` kroz ceo tok (test sa VP8 snimkom), test promenljivog FPS-a (vreme kadra iz videa, ne iz rednog broja), trajanje videa iz metapodataka samo kad su verodostojni (MediaRecorder webm često prijavljuje 1000 fps), `tools.export_trip` | Probu sa pravim telefonom, ngrok i dva laptopa radi čovek |
| 05.12.2026. | Nikola (+AI) | Spojene BE/ML grane Sprintova 1–3 u `dev` sa Jovanovim FE-om; proveren `/record` ↔ BE: format telemetrije i polja otpremanja se poklapaju, OpenCV čita VP9 u mp4 (Chrome/Edge), dodat test | Verzije ugovora preimenovane hronološki (Jovanova 0.3.3, BE 0.3.4 i 0.3.5) |
| 05.12.2026. | Nikola (+AI) | Ispravka: `seed --reset` više ne briše fajl baze nego prazni tabele | Kad se baza obriše dok uvicorn radi, server zadrži otvorene konekcije ka starom (obrisanom) fajlu, a nove otvara ka novom, pa je smoke posle reset-a dobijao 404 za upravo otpremljenu vožnju. Dodat test |
| 05.12.2026. | Jovan (+AI) | Integraciona provera FE nad pravim BE-om (mock detektor, seed): mapa, svi filteri, lista, statistika, otpremanje, polling, detalj vožnje i oštećenja, promena statusa i `/record` → BE rade bez izmena u ugovoru. Snimak iz `/record` (VP9 u mp4, 9 s) obrađen za 2 s: 19 kadrova, 3 udara, sve detekcije potvrđene; treće otpremanje istog snimka → ista 4 oštećenja sa `trips_count` 3, bez duplikata. FE ispravke: srpska množina („4 nova oštećenja“) i mapa vožnje bez rute se prilagođava detekcijama (seed vožnje nemaju telemetriju) | Brojevi iz mock režima pokazuju samo da tok radi. Pravi telefon još nije probao |
| 05.12.2026. | Nikola (+AI) | FE + BE zajedno, prvi put nad pravim serverom (headless Chrome): mapa, filteri, lista, otpremanje `dev1` kroz formu, detalj vožnje, detalj oštećenja i promena statusa, 404 stranice, `/record` | Sve radi; jedine greške u konzoli su očekivani 404 za nepostojeće vožnje/oštećenja. `npm run build` bez grešaka |
| 05.12.2026. | Nikola (+AI) | Sprint 4 BE: `YoloDetector` (klase RDD D00–D40 → naše klase, okvir iz centra u gornji levi ugao, odsecanje na ivici slike), `POST /api/detect`, `requirements-yolo.txt`; provereno sa COCO `yolo11n.pt` (ista mreža) i izmerena brzina na CPU-u (§8.1) | Konačne težine iz Colab-a se samo kopiraju u `weights/best.pt`. Test je našao grešku u odsecanju okvira na levoj ivici, ispravljena |
| 05.12.2026. | Nikola (+AI) | Međuprovera sa `last.pt` iz E1 posle 10. od 30 epoha (val mAP50 0,305): ceo tok sa `DETECTOR=yolo` radi; kroz `POST /api/detect` na 300 nasumičnih slika iz test podele (prag 0,35, poklapanje IoU ≥ 0,5): precision 69 %, recall 15 % (rupe 64 % / 16 %), ~20 ms po slici na CPU-u; okviri modela se poklapaju sa oznakama, pa su format okvira i preslikavanje klasa ispravni. Na `dev1` nijedna detekcija ≥ 0,35 (najveća 0,34) | Nedotrenirani model, brojevi nisu rezultat (zvanični su u §8.1 posle treninga). `dev1` nije dobar test modela: snimak sa Wikimedia-e bez popisanih stvarnih oštećenja, ground truth su samo simulirani udari |
| 05.12.2026. | Jovan (+AI) | Sprint 4, FE: stranica „Detekcija“ (izbor ili fotografisanje slike, okviri preko slike obojeni po grupi rupa/pukotina, tabela klasa i pouzdanosti, vreme modela, upozorenje kad server radi u mock režimu) i traka u zaglavlju sa režimom detektora iz `/api/health` | Provereno nad Nikolinom granom `be/sprint-4-yolo` (mock): jpg, png, pokvaren fajl (400), slika > 20 MB (odbijena u browser-u), okvir na tačnom mestu. Fotografija sa EXIF rotacijom: OpenCV je okreće isto kao browser (400×800), pa okviri ostaju na mestu. Kad BE ne radi, Vite proxy vraća 502; FE to sada prikazuje kao „Server nije dostupan“ |
| 05.12.2026. | Nikola (+AI) | Sprint 5 BE: geokodiranje (Nominatim, keš ~10 m, 1 zahtev/s, samo nova oštećenja; prioritet se računa posle njega), pravilo i šablon prijave (`reports.py`, srpska množina, lokalno vreme), automatska prijava u pipeline-u, `POST /api/damages/{id}/report`, prijave u seed podacima. Provera uživo na `dev1` sa pravim Nominatim-om: 8 novih oštećenja → „Bulevar Nemanjića, Medijana“, tip puta `tertiary`; jedno je na delu raskrsnice bez imena u OSM-u (ulica prazna, prijava kaže „nepoznata ulica“) | Geokodiranje usporava obradu za ~1 s po novom oštećenju (Nominatim pravilo). Pad Nominatim-a ne obara vožnju, samo ostavlja polja prazna. U prijavi je link ka slici relativan (`/media/...`); za slanje van sistema trebaće pun URL (dalji rad) |
| 05.12.2026. | Nikola (+AI) | Sprint 6 BE: demo vožnje iz seed-a dobijaju GPS telemetriju i rutu na mapi: jedna ruta kroz svih 12 ulica (29,9 km, OSRM, sačuvana uz seed da radi bez interneta), vožnje voze njene delove (cela, prvih 65 %, poslednjih 65 %); oštećenje vide samo vožnje koje prođu pored njega, a vreme detekcije odgovara trenutku prolaska. Uputstvo za čist start pred demo u README | Ranije su demo vožnje „videle“ oštećenja po celom gradu bez rute, pa detalj vožnje nije imao smisla. Kreće se od istih ulica, pa mapa oštećenja izgleda isto |
| 05.12.2026. | Jovan (+AI) | Sprint 5, FE: na detalju oštećenja kartica „Prijava nadležnima“ (tekst prijave, oznaka „automatski“ ili „ručno“, „Kopiraj“, „Preuzmi .txt“, „Generiši prijavu“ / „Generiši ponovo“; za popravljena i odbačena dugme ne postoji); na mapi filter po opštini (spisak opština se pravi iz svih oštećenja, jer posebnog endpointa nema) i plavi prsten oko markera prijavljenih oštećenja; na vožnji istaknuta napomena kad je obrada napravila automatske prijave. Provereno nad pravim BE-om (mock, seed): filter „Crveni Krst“ 34 → 5 oštećenja, ručna prijava prebacuje `new` → `reported`, ponovno generisanje automatske daje „ručno“, `409` za odbačeno, sadržaj `.txt` fajla, mobilni prikaz | Kopiranje ide preko Clipboard API-ja, koji radi samo na HTTPS-u (ngrok) i `localhost`-u; preko `http://<IP>` u lokalnoj mreži koristi se rezervni način (označi tekst + `copy`), a ako ni on ne uspe, tekst ostaje označen za ručno kopiranje. Prsten označava samo status „prijavljeno“: „u popravci“ ima sopstvenu boju u listi |
| 05.12.2026. | Nikola (+AI) | Opciona stavka „verovatno popravljeno“ (O14): brojač promašaja po oštećenju, polja `missed_trips` i `fixed_suggested`, filter u listi, ugovor 0.4.0; seed pravi i takva oštećenja (preklapanje demo vožnji prošireno na 30 % rute). Provera na `dev1`: vožnja je prošla pored demo oštećenja na Bulevaru Nemanjića koje nije videla, pa je ono dobilo drugi promašaj i predlog | Stara lokalna baza nema novu kolonu: server javlja da treba pokrenuti `seed --reset` |
| 05.12.2026. | Nikola (+AI) | Proba finalnog repoa: `git archive` u prazan folder, pa pokretanje od nule samo po README-u (Linux): 160 testova, seed, server, smoke na `dev1`, FE build. Nađeno i ispravljeno: prazan folder `reports/` je ulazio u arhivu; README je i dalje tvrdio da kod „je u izradi“ i nije objašnjavao režime rada | Na Windows-u ponoviti pred predaju |
| 05.12.2026. | Nikola (+AI) | Bazni trening E1 završen (Colab, 30 epoha, 1 h 53 min): test mAP50 0,441, mAP50-95 0,204, P 0,540, R 0,422; rupe mAP50 0,421. Model u `backend/weights/best.pt`, rezultati u `backend/ml/results/e1-baseline/`. Analiza praga na celoj test podeli, `DETECTION_CONF` 0,35 → 0,25. Na `dev1` jedine detekcije su hauba vozila (lažne poprečne pukotine). `train.py --resume` i `RESUME` u notebook-u za nastavak prekinutog treninga (provereno na mini-skupu); notebook podešen za E2 | §8.1, §8.4. Krive nisu zasićene, pa je E2 sa 100 epoha opravdan |
| 05.12.2026. | Jovan (+AI) | Sprint 6, FE uglačavanje. Prvo pregled svih stranica u tri stanja (prazna baza, server ugašen, seed podaci), na računaru i telefonu (390 px), pa ispravke: jedna komponenta za prazna stanja i greške (šta se desilo + šta dalje: „Pokušaj ponovo“, „Poništi filtere“, „Otpremi vožnju“); 404 („Vožnja #7 ne postoji“) se razlikuje od nedostupnog servera; prazna baza na mapi više ne kaže „nema za izabrane filtere“; oznaka servera u zaglavlju se posle pada proverava na 5 s umesto 30 s; na telefonu se filteri mape sklapaju iza dugmeta, pa je lista prioriteta odmah ispod mape; izbor fajlova u formi za vožnju sa srpskim natpisima i veličinom fajla; narandžasta iz logoa kao akcenat (aktivna stavka menija, fokus tastature) i podnaslov „putna oštećenja“ | Provereno u headless Edge-u: „Pokušaj ponovo“ posle podizanja servera učita podatke, otpremanje kroz novu formu radi, nema grešaka u konzoli. Na telefonu (pravi uređaj) još nije probano |
| 05.12.2026. | Jovan (+AI) | FE za „verovatno popravljeno“ (O14, ugovor 0.4.0): tipovi `missed_trips` i `fixed_suggested`; oznaka „verovatno popravljeno“ u listi, popup-u i na detalju; marker sa isprekidanim zelenim obodom i bledim punjenjem (i u legendi); filter „Samo verovatno popravljena“; na detalju kartica sa brojem vožnji koje su prošle bez detekcije i dugme „Potvrdi: popravljeno“. Provereno nad seed podacima: filter daje 2 oštećenja, potvrda prebacuje #32 u `fixed` i ono nestaje sa podrazumevane mape | Status se menja samo potvrdom dispečera, kako O14 i traži. Nema dugmeta „nije popravljeno“: brojač se sam vraća na 0 kad sledeća vožnja ponovo vidi oštećenje |
| 05.12.2026. | Jovan (+AI) | Radna verzija izveštaja za fazu 4 (`reports/faza-4.md`): šta MVP radi, arhitektura u jednoj slici (`reports/img/arhitektura.svg`), AI komponente sa stanjem, funkcionalnosti po korisnicima, dva snimka ekrana sa demo podacima, provera sistema, ograničenja i koraci do konačne verzije | Brojevi su uzeti samo iz ovog dokumenta. Tabele rezultata modela (§8.1), naših snimaka (§8.2) i primedbi sa prezentacije (§10) su ostavljene prazne sa oznakom ⚠, jer još nisu izmerene; međuprovera posle 10 epoha je navedena uz napomenu da nije konačni rezultat |
| 05.12.2026. | Jovan (+AI) | FE dopune pred testiranje kod korisnika: u listi oznaka „automatski“ za automatski prijavljena oštećenja (scenario faze 5 ima zadatak „nađi automatski prijavljena“); izbor redosleda liste (prioritet, ozbiljnost, najskorije viđena; stavka prikazuje vrednost po kojoj se sortira); panel „Ulice sa najviše oštećenja“ iz statistike, gde klik izabere najhitnije oštećenje te ulice (API nema filter po ulici, pa se bira iz učitane liste). Pokretanje od nule na Windows-u (Git Bash) po README-u, iz `git archive` u prazan folder: instalacija, 160 testova, server, seed, smoke (snimak iz `/record`), `npm install`, build, dev server i stranice bez grešaka | U README-u blok „Testovi“ nije radio kad se pokrene redom (`cd frontend` posle `cd backend`); ispravljen. Toplotna mapa (opciono) nije rađena: tražila bi novu biblioteku, a panel ulica odgovara na isto pitanje („gde je najgore“) |
| 05.12.2026. | Nikola (+AI) | Opis korišćenja: radni tok MVP-a po ulogama (§4.1), značenje statusa i oznaka (§4.2), kako bi izgledao pravi proizvod: uloge, prijavljivanje, slanje prijava, server, privatnost (§4.3); pitanje za odbranu „ko koristi sistem i gde ide prijava“ | Na pitanje iz tima „ko prijavljuje i gde“: u MVP-u prijava je gotov tekst koji dispečer prosleđuje, a slanje i uloge su svesno van opsega. Dodate i namenske kamere na službenim vozilima grada kao izvor snimaka u pravom proizvodu |
| 05.12.2026. | Nikola (+AI) | `train.py --resume` radi i na drugom računaru: putanje iz checkpoint-a (skup, folder rezultata sa Colab-a) zamenjuju se lokalnim, a uređaj i `--batch` mogu da se promene; uputstvo u `backend/ml/README.md` §3 | Colab je posle ~10 epoha E2 uskratio GPU (ograničenje besplatnog plana). Provereno na pravom Colab checkpoint-u E1 (epoha 9): lokalno na CPU-u nastavio od 11. epohe sa lokalnim skupom i folderom |
