# PLAN.md – plan izrade RupAI MVP-a

Plan prati faze iz zadatka predmeta (*Inteligentni sistemi 2026/27 – Projekat, izrada AI MVP*). Za svaku fazu su navedeni izlaz koji predajemo i zadaci za **BE** (backend + ML) i **FE** (frontend).

- Oznake: `[ ]` nije počelo · `[~]` u toku · `[x]` gotovo. Ko završi zadatak, odmah ga označi (vidi [AGENTS.md](AGENTS.md#9-checklist-pre-završetka-zadatka-obavezno-i-za-ai-agente)).
- Tag **[ML]** označava zadatke iz AI dela (model, fuzija, klasterovanje, bodovanje). Žive u `backend/`, ali ih može raditi zasebna osoba.
- **Rokovi** se objavljuju na MST. Upisuju se u tabelu ispod čim budu poznati, a do tada važe okvirne procene.
- Ovo je **razvojni** repo. Na kraju svakog sprinta i faze stavlja se git tag (`sprint-N`, `faza-N`), a od tih tagova se na kraju pravi finalni repo sa čistim commit-ovima (AGENTS.md §8.1).

## Tim i podela

| Član | Uloga | Primarno zaduženje u razvoju (predlog, menja se po dogovoru) |
|---|---|---|
| Nikola Begović (2396) | Vođa tima, ML inženjer | **[ML]**: model, fuzija senzora, klasterovanje, bodovanje; izveštaji i komunikacija sa nastavnikom |
| Jovan Banković (2377) | Implementacija i integracija | **BE** (API, baza, pipeline, prijave) + **FE** (mapa, vožnje, detalj oštećenja, snimanje telefonom); snimanje test vožnji; vizuelni identitet i demo |

> Ako FE i BE razvijaju dve osobe paralelno, jedini ugovor između njih je [ARCHITECTURE.md](ARCHITECTURE.md). FE do kraja Sprinta 2 radi nad mock podacima (`DETECTOR=mock`, `GEOCODER=none`, `python -m tools.seed`), pa ne čeka BE.

## Rokovi

| Faza | Izlaz | Rok (MST) | Okvirno trajanje | Status |
|---|---|---|---|---|
| 1. Inicijalna faza | Tim, naslov, akronim, opis | 16.11.2026. | – | ✅ predato |
| 2. Definisanje problema | Izveštaj: korisnici, osnovne i AI funkcionalnosti | _TBD_ | ~1 nedelja | 📝 izveštaj spreman ([reports/faza-2.md](reports/faza-2.md)), čeka pregled tima i predaju |
| 3. Tehnologije i skupovi podataka | Korigovani izveštaj + tehnologije + dataset-ovi | _TBD_ | ~1–2 nedelje | 📝 izveštaj spreman ([reports/faza-3.md](reports/faza-3.md)), čeka pregled tima i predaju; bazni trening (E1) još nije urađen |
| 4. Razvoj MVP-a i dorade | Prezentacija MVP-a, korekcije, konačna verzija | _TBD_ | ~6–8 nedelja | 📝 radna verzija izveštaja ([reports/faza-4.md](reports/faza-4.md)); rezultati konačnog modela upisani (§5.1); polja ⚠ čekaju naše snimke (§8.2) i prezentaciju (§10) |
| 5. Testiranje kod korisnika | Prezentacija potencijalnim korisnicima | _TBD_ | ~1–2 nedelje | ⬜ |

---

## Faza 1 – Inicijalna faza ✅

- [x] Formiranje tima (2 člana)
- [x] Naslov, akronim i kratak opis: *RupAI – Uočavanje Putnih oštećenja uz AI*
- [x] Spisak članova poslat predmetnom nastavniku

---

## Faza 2 – Definisanje problema

**Izlaz:** izveštaj sa definicijom funkcionalnosti sistema → `reports/faza-2.md`, generiše se na zahtev po [AGENTS.md §10](AGENTS.md#10-izveštaji-po-fazama-za-profesora). Materijal se piše u [DESCRIPTION.md](DESCRIPTION.md) (sekcije 2–4).

### Sadržaj izveštaja
- [x] **Ciljne grupe korisnika** (opisane u DESCRIPTION.md §2): služba za održavanje puteva (primarni korisnik), vozači i flote (izvor podataka), građani i lokalna samouprava (sekundarni korisnici)
- [x] **Osnovne funkcionalnosti** (bez AI): upload vožnje, mapa oštećenja, lista i filteri, detalj oštećenja, promena statusa, istorija vožnji
- [x] **AI funkcionalnosti**: (1) detekcija oštećenja na snimku, (2) fuzija sa GPS-om i akcelerometrom, (3) spajanje nalaza iz više vožnji, (4) ocena ozbiljnosti i prioriteta + automatska prijava po pravilu
- [x] Korisničke priče (5–8) i scenario demonstracije
- [x] Šta MVP **ne** radi (van opsega): nativna mobilna aplikacija (snimamo preko browser-a), detekcija u realnom vremenu na telefonu, nalozi korisnika, slanje prijava i integracija sa gradskim sistemima, LLM asistent (dalji rad)

### BE
- [x] Inicijalizacija `backend/`: `requirements.txt`, FastAPI „hello“, `GET /api/health`, `.env.example`, `.gitignore`
- [ ] Prvi nacrt modela podataka i API-ja dogovoren i upisan u ARCHITECTURE.md (verzija 0.1.0 ✔ postoji, proći zajedno)

### FE
- [x] Inicijalizacija `frontend/`: Vite + React + TS, react-router, Vite proxy ka :8000
- [x] Skica ekrana (papir/Figma/Excalidraw): mapa, detalj, vožnje. Ide u izveštaj kao ilustracija funkcionalnosti → [reports/img/skica-ekrana.svg](reports/img/skica-ekrana.svg) (mapa, detalj, vožnje, `/record`)

---

## Faza 3 – Izbor tehnologija i skupova podataka

**Izlaz:** korigovani izveštaj iz faze 2 + izabrane tehnologije + skupovi podataka (DESCRIPTION.md §5–6) → `reports/faza-3.md` (AGENTS.md §10).

### Analiza (za izveštaj)
- [x] Tabela tehnologija sa obrazloženjem (FastAPI, SQLite/SQLModel, React/Vite/Leaflet, Ultralytics YOLO, OpenCV)
- [x] Poređenje pristupa za detekciju: YOLO (jednostepeni) vs. Faster R-CNN (dvostepeni) vs. segmentacija; izbor i razlog
- [x] Poređenje skupova podataka: **RDD2022**, Kaggle/Roboflow pothole skupovi; izbor podskupa za trening. Naši snimci služe samo za test
- [x] Snimanje telefonom: browser (PWA) + ngrok vs. nativna aplikacija vs. deploy na server; izbor (DESCRIPTION.md O1, O10)
- [x] Obrazloženje zašto je prijava šablonska, a ne LLM (DESCRIPTION.md O6)
- [~] Proveriti i upisati licence: RDD2022 (✔ CC BY-SA 4.0 za slike, potvrđeno na github.com/sekilab/RoadDamageDetector), Ultralytics (AGPL-3.0; za akademski projekat u redu), OSM/Nominatim (ODbL + pravila korišćenja: najviše 1 zahtev/s, identifikacija aplikacije)

### BE
- [x] **[ML]** Preuzimanje RDD2022 i analiza: broj slika i instanci po klasi i zemlji (grafik ide u izveštaj) → DESCRIPTION.md §6, `backend/ml/rdd2022_stats.png`
- [x] **[ML]** `ml/prepare_rdd2022.py`: konverzija XML → YOLO txt, zadržavanje 4 klase (D00, D10, D20, D40), izbor podskupa (predlog: Češka + Norveška + Japan, uz deo Indije zbog rupa), podela train/val/test
- [x] **[ML]** `ml/train.py` (trening + evaluacija na test podeli → `test_metrics.json`) i `ml/train.ipynb` (Colab); tok proveren lokalno na CPU-u na mini-skupu (2 epohe)
- [x] **[ML]** Bazni trening `yolo11n` ili `yolov8n` u Colab-u (~30 epoha) da se proveri da tok radi; zabeležiti mAP50 u DESCRIPTION.md (pokreće Nikola: `train.ipynb` na Colab GPU-u, a ako Colab ne dodeli GPU, `train.py` na računaru sa AMD RX 6800 XT preko ROCm-a, vidi `backend/ml/README.md` §3C)
- [x] `tools/simulate_trip.py`: ruta + trajanje → GPS 1 Hz ravnomerno duž rute (sa malim šumom), akcelerometar 50 Hz (gravitacija + šum + udari u `--hits` sekundama). Služi za razvoj pre nego što imamo snimke sa telefona, i kao rezerva
- [x] `sample_data/routes/<ulica>.json`: bar jedna ruta kroz Niš (tačke sa OSM-a / geojson.io) → `bulevar-nemanjica.json` (1,94 km, OSRM nad OSM)
- [x] Kratak razvojni video bilo kog puta (može i sa interneta, samo lokalno, ne u git) + simulirana telemetrija → `sample_data/trips/dev1/` za Sprint 2 (video sa Wikimedia Commons, CC BY-SA 4.0; izvor i komande u `sample_data/README.md`)

### FE
- [x] Osnovni layout (navigacija, stranice-prazne ljušture)
- [x] Leaflet mapa centrirana na Niš sa OSM pločicama
- [x] `src/api/types.ts` po ARCHITECTURE.md v0.1.0 (urađeno po aktuelnoj verziji ugovora, 0.3.1; uključuje i format telemetrije za `/record`)

---

## Faza 4 – Razvoj MVP-a i dorade nakon prezentacije

**Izlaz:** prezentacija MVP-a nastavniku/drugim timovima → korekcije → konačna verzija; kratak prateći izveštaj `reports/faza-4.md` (AGENTS.md §10).

Razvoj je podeljen u 6 sprintova po ~1–1,5 nedelju. ML trening (Nikola) teče paralelno od faze 3, a u Sprintu 4 se samo integriše. Svaki sprint se završava **radnim demom** (makar u mock režimu).

### Sprint 1 – Kostur i ugovor (sve radi sa lažnim podacima)

**BE**
- [x] `config.py`, `db.py`, `models.py` (Trip, Detection, Damage + enumi), `schemas.py`
- [x] `GET /api/damages`, `GET /api/damages/{id}`, `PATCH /api/damages/{id}`, `GET /api/stats`
- [x] `tools/seed.py`: ~40 demo oštećenja na stvarnim ulicama Niša (različite klase, ozbiljnosti i statusi; 12 ulica iz OSM-a, 3 demo vožnje, sintetičke slike kadrova sa okvirom)
- [x] `/media` static; CORS za :5173 (javno je samo `/media/frames/`, ne baza i ne video snimci)
- [x] `tests/test_api.py`: smoke testovi gornjih endpointa

**FE**
- [x] `api/client.ts` + `hooks/useFetch.ts`
- [x] `MapPage`: markeri obojeni po `severity_level`, popup (klasa, ozbiljnost, ulica, link na detalj)
- [x] Bočna lista „Prioriteti“ (sortirano po `priority_score`), klik centrira mapu
- [x] Filteri: klasa, min. ozbiljnost, status, samo potvrđeno
- [x] Kartice sa statistikom (`/api/stats`)
- [x] `labels.ts`: srpski nazivi enum vrednosti; `SeverityBadge`, `StatusBadge`

**Demo:** mapa Niša sa seed oštećenjima, filteri rade.

### Sprint 2 – Pipeline sa mock detektorom

**BE**
- [x] `POST /api/trips` (upload u `data/uploads/{id}/`, validacija telemetrije, `BackgroundTasks`)
- [x] `GET /api/trips`, `GET /api/trips/{id}` (sa `route`, `progress`), `GET /api/trips/{id}/detections`
- [x] `services/sensors.py`: `parse_telemetry`, `interpolate_gps`, `detect_shocks` + testovi
- [x] `services/detector.py`: `MockDetector` + `get_detector()`
- [x] `services/pipeline.py`: `sample_frames` (OpenCV), `process_trip`, čuvanje kadrova sa bbox-om (neuspela obrada briše svoje delimične rezultate; vožnje prekinute restartom servera dobijaju `failed`)
- [x] **[ML]** `services/fusion.py`: `locate_detection` + testovi (udar u prozoru / bez udara / bez akcelerometra)
- [x] **[ML]** `services/clustering.py`: `haversine_m`, `assign` + testovi (ista rupa iz 2 vožnje → 1 Damage; rupa i pukotina na 3 m → 2 Damage)
- [x] **[ML]** `services/scoring.py`: `severity`, `severity_level`, `priority` + testovi
- [x] `sample_data/trips/dev1/` (razvojni video + simulirana telemetrija)
- [x] `tools/smoke.py` (AGENTS.md §4.4, korak 4): upload iz `sample_data/trips/<ime>`, čekanje obrade, ispis rezultata i precision/recall po `ground_truth.json`
- [x] `tools/seed.py --reset` (urađeno u Sprintu 1; briše `data/` samo ako u njemu nema tuđih fajlova)

**FE**
- [x] `TripsPage`: lista vožnji + forma za upload (video, telemetrija, naziv, `video_offset_s`)
- [x] Polling statusa na 2 s, progress bar, prikaz greške
- [x] `TripPage`: ruta kao polyline, detekcije kao tačke (potvrđene i nepotvrđene različito), osnovna statistika vožnje
- [x] `DamagePage`: podaci, istorija detekcija, promena statusa
- [x] `BBoxImage`: slika kadra sa nacrtanim okvirom (ako BE već nacrta okvir, samo `<img>`) (za sada samo `<img>`, jer BE crta okvir na kadru; crtanje okvira na FE stiže sa `DetectPage` u Sprintu 4)

**Demo:** upload `dev1` → obrada → nova oštećenja na mapi. Ista vožnja ponovo → postojeća oštećenja dobijaju `trips_count` 2 umesto da nastanu duplikati (u mock režimu).

### Sprint 3 – Snimanje telefonom (PWA + ngrok) i naši test snimci

Cilj: vožnje snimamo telefonom preko browser-a, sa pravim GPS-om i akcelerometrom, i od njih pravimo test skup. Detalji su u ARCHITECTURE.md §10.1 i AGENTS.md §4.5.

**BE**
- [x] `POST /api/trips` prima i `.webm`; vreme kadra se čita iz videa (`CAP_PROP_POS_MSEC`), a test pokriva snimak promenljivog FPS-a (lažni capture sa nepravilnim vremenima kadrova + pravi webm/VP8 kroz ceo tok; pravi snimak sa telefona tek treba proveriti)
- [x] OpenCV mora da čita i snimak iz Chrome/Edge-a: `video/mp4` sa **VP9** kodekom (ne H.264); proveriti `sample_frames` na takvom fajlu (test: VP9 u mp4 kroz ceo tok, uz VP8 u webm)
- [x] `tools/export_trip.py <trip_id> <folder>`: vožnja iz baze → `sample_data/trips/<ime>/`
- [ ] Proći ngrok uputstvo (AGENTS.md §4.5) na Windows-u i Linux-u i ispraviti ga gde ne odgovara
- [ ] Probati postavku sa dva laptopa (AGENTS.md §4.6): BE na jačem laptopu (`--host 0.0.0.0`), FE + ngrok na drugom; prvo varijanta A (ista mreža / hotspot)

**FE**
- [x] `vite.config.ts`: `server.allowedHosts` za ngrok/cloudflare domene; proxy ka `BACKEND_URL` iz `.env.local` (`changeOrigin`, header `ngrok-skip-browser-warning`) (urađeno odmah pri inicijalizaciji u fazi 2)
- [x] `RecordPage` (`/record`), prikaz za mobilni: dugme za dozvole (uključujući `DeviceMotionEvent.requestPermission()` na iOS-u), pregled kamere, status GPS-a i akcelerometra
- [x] `useCamera.ts`: `getUserMedia` (zadnja kamera, 720p) + `MediaRecorder` (izbor podržanog tipa, ~2,5 Mbps)
- [x] `useSensors.ts`: `watchPosition` + `devicemotion` → telemetrija v1 sa istim satom kao video (`t0` pri startu)
- [x] Tokom snimanja: wake lock, brojač vremena, broj GPS tačaka, indikator „udar!“
- [x] Stop → naziv → upload sa progress barom → `/trips/{id}` (uz „Sačuvaj na telefon“ ako upload ne uspe, da snimak ne propadne)
- [x] `manifest.webmanifest` + ikonica (bez service worker-a)
- [ ] Test na pravom telefonu: Android Chrome (obavezno), iOS Safari (ako neko ima iPhone) (ceo tok je proveren u headless Edge-u sa lažnom kamerom, emuliranim GPS-om i sintetičkim akcelerometrom; pravi telefon preko ngrok-a radi čovek, AGENTS.md §4.4 korak 7)

**Test snimci (Jovan)**
- [ ] Probna vožnja od 1–2 min → provera: video se obrađuje na BE, GPS tačke prate ulicu na `/trips/{id}`, udari na rupama se vide u akcelerometru
- [ ] Snimiti **2 vožnje iste ulice** sa nekoliko jasno vidljivih rupa (Niš ili drugde): telefon u držaču, horizontalno, dnevna svetlost, ~30–40 km/h
- [ ] `export_trip` za obe → `sample_data/trips/<ime>/`; videi na zajednički Drive
- [ ] `ground_truth.json` za oba snimka (ARCHITECTURE.md §5.1): gledanjem videa popisati svako oštećenje, interval `t_from`–`t_to` i klasu
- [ ] **Rezerva**, ako `/record` ne bude spreman na vreme: obični video kamerom telefona + `sample_data/routes/<ulica>.json` + `simulate_trip.py --hits ...` (sekunde prelaska preko rupa sa snimka)

**Demo:** vožnja snimljena telefonom → automatski upload → oštećenja na mapi na mestima gde su stvarno bila.

### Sprint 4 – Pravi model

**BE**
- [x] **[ML]** Konačni trening, tj. dotreniranje unapred istreniranog YOLO-a (COCO težine) na izabranom podskupu RDD2022 (Colab GPU, 80–100 epoha, augmentacije po podrazumevanim postavkama Ultralytics-a) (E2: 100 epoha, `e2-final`; model u `backend/weights/best.pt`)
- [x] **[ML]** Evaluacija na test skupu: mAP50, mAP50-95, precision/recall po klasi, matrica konfuzije → DESCRIPTION.md (E2: mAP50 0,475, rupe 0,483; analiza praga 0,25/0,35/0,5)
- [ ] **[ML]** Test na naša 2 snimka: `tools.smoke` sa `DETECTOR=yolo` → TP/FP/FN, precision, recall naspram `ground_truth.json` → DESCRIPTION.md §8.2; izdvojiti primere grešaka (senke, šahtovi, zakrpe)
- [ ] **[ML]** Podesiti `DETECTION_CONF` na našim snimcima (npr. 0,25 / 0,35 / 0,5) i zapisati kompromis precision–recall (na test podeli RDD2022 urađeno za E1 i E2, podrazumevano 0,25; ostaje provera na našim snimcima)
- [ ] **[ML]** (opciono) Ako je recall za rupe slab: dodati javni pothole skup (Kaggle/Roboflow) u trening i uporediti pre/posle. Kadrovi iz naša 2 test snimka ne idu u trening
- [x] `YoloDetector` u `services/detector.py`; `DETECTOR=yolo` radi end-to-end (provereno sa COCO `yolo11n.pt`, ista mreža; sa našim `best.pt` se samo zameni fajl)
- [x] `POST /api/detect`
- [x] Merenje vremena obrade demo vožnje na CPU-u. Ako je presporo: smanjiti `SAMPLE_FPS` ili `IMG_SIZE`, ništa složenije (56 s videa za 4 s, ~20 ms po kadru na Ryzen 7 7840HS; nije potrebno ništa menjati)

**FE**
- [x] `DetectPage`: upload slike, crtanje okvira (canvas/absolutni div-ovi), klasa + pouzdanost, vreme inferencije (apsolutni div-ovi preko slike; na telefonu se može i fotografisati)
- [x] Traka sa režimom rada (`/api/health`): „Detektor: YOLO / mock“ (u gornjoj traci, osvežava se na 30 s; „Server nije dostupan“ kad BE ne radi)

**Demo:** naš snimak sa telefona → stvarne detekcije modela na mapi, sa precision/recall naspram ground truth-a.

### Sprint 5 – Geokodiranje, prioritet, prijave

**BE**
- [x] `services/geocoding.py`: Nominatim reverse (ulica, `city_district`/`suburb` → opština, `highway` → `road_type`), keš, 1 zahtev/s
- [x] Prioritet uključuje `road_type`; ponovni proračun posle geokodiranja
- [x] `services/reports.py`: `should_auto_report` (pravilo §8.6) + `build_report` (šablon, tabela preporuka) + testovi (prag, potvrda, status ≠ `new`, tačan tekst za poznato oštećenje)
- [x] Auto-prijava u pipeline-u (korak 9) + `Trip.auto_reported_count`
- [x] `POST /api/damages/{id}/report` (ručna prijava)
- [ ] Provera pravila na demo vožnjama: koliko oštećenja je auto-prijavljeno, koliko od njih su lažne detekcije → DESCRIPTION.md (čeka konačni model i naše snimke; u mock režimu `dev1` daje 0 auto-prijava jer mock rupe imaju ozbiljnost 52–56)

**FE**
- [x] `DamagePage`: prikaz prijave (oznaka „automatski“ / „ručno“), dugme „Generiši prijavu“ ako je nema, „Kopiraj“, „Preuzmi .txt“
- [x] Mapa: filter po opštini; prijavljena oštećenja imaju drugačiji izgled markera
- [x] `TripPage`: broj auto-prijavljenih oštećenja posle obrade

**Demo:** ceo scenario sa odbrane (vidi ispod).

### Sprint 6 – Uglačavanje i prezentacija

- [x] **BE** Čist start za demo: `seed --reset` + oba naša snimka kroz `tools.smoke`, jednom komandom ili kratkim uputstvom u README (uputstvo u README; imena foldera upisati kad snimci postoje)
- [x] **BE** `tools.seed`: demo vožnje nemaju fajl telemetrije, pa im je `route` prazan i na `/trips/{id}` nema linije rute (FE tada mapu prilagođava detekcijama). Za lepši demo seed može da upiše i telemetriju duž ulica (vožnje voze delove jedne rute kroz svih 12 ulica, 29,9 km iz OSRM-a, `tools/seed_route.json`; oštećenje vide samo vožnje koje prođu pored njega, u trenutku prolaska)
- [ ] **BE** Kalibracija parametara (§8 u ARCHITECTURE.md) na demo vožnjama; promene upisati u DESCRIPTION.md
- [x] **FE** Vizuelni identitet (logo, boje), prazna stanja, poruke o greškama, osnovni responsive
- [ ] README finalnog repoa: provera da je samodovoljan (opis, pokretanje na Windows-u i Linux-u, snimanje telefonom, testovi), bez linkova ka razvojnim fajlovima (05.12.: `git archive` u prazan folder i pokretanje od nule po README-u na Linux-u prošlo: testovi, seed, server, smoke, FE build; 05.12. isto na Windows-u (Git Bash): sve prolazi, ispravljen blok „Testovi“ u README-u; ponoviti na kraju)
- [ ] Prezentacija (10–15 min): problem → rešenje → arhitektura → AI komponente → demo uživo → rezultati → ograničenja
- [ ] **Prezentacija nastavniku/drugim timovima**, beleženje primedbi u DESCRIPTION.md („Povratne informacije“)
- [ ] Korekcije po primedbama → **konačna verzija MVP-a** (tag `v1.0` u git-u)
- [ ] **Finalni repo:** novi repozitorijum sa po jednim commit-om za svaki tag (AGENTS.md §8.1); provera da se iz njega projekat pokreće od nule po README-u

### Opciono (samo ako ostane vremena)
- [x] ⚪ Detekcija „popravljeno“: vožnja prođe pored poznatog oštećenja i ne vidi ga N puta → predlog statusa `fixed` (BE; N = 2, DESCRIPTION O14)
- [x] ⚪ **FE** Oznaka „verovatno popravljeno“ na mapi i detalju oštećenja (`fixed_suggested`), filter u listi i dugme „Potvrdi: popravljeno“ (`PATCH` → `fixed`)
- [ ] ⚪ Toplotna mapa oštećenja po ulicama

### Scenario demonstracije (cilj faze 4)
1. Mapa Niša sa postojećim oštećenjima i listom prioriteta.
2. Upload našeg snimka 1 (video + telemetrija) → praćenje obrade → oštećenja iz te ulice se pojavljuju.
3. Upload snimka 2 iste ulice → ista oštećenja dobijaju potvrdu iz druge vožnje (`trips_count` 1 → 2, ozbiljnost raste), bez duplikata.
4. Poređenje sa ručno popisanim rupama: „u videu ima N rupa, sistem je našao X, lažnih Y“.
5. Detalj oštećenja: kadar sa okvirom, udar, ocena.
6. To oštećenje je prešlo prag, pa je sistem **sam** napravio prijavu (status „prijavljeno“, oznaka „automatski“); za drugo, manje oštećenje dispečer klikne „Generiši prijavu“.
7. Uživo: telefon otvori `/record` preko ngrok linka, snimi 10–20 s (npr. hodnik ili sto), i vožnja se pojavi u listi i obradi.
8. `/detect`: model na slici koju donese neko iz publike.

---

## Faza 5 – Testiranje i provera funkcionalnosti kod korisnika

**Izlaz:** prezentacija MVP-a potencijalnim korisnicima + zabeležene povratne informacije; kratak izveštaj `reports/faza-5.md` (AGENTS.md §10).

- [ ] Izbor 5–8 ispitanika: neko iz službe za održavanje puteva ili lokalne samouprave (ako je moguće), profesionalni vozači (taksi, dostava), obični vozači, kolege
- [ ] Scenario testiranja: 4–5 zadataka („Pronađi najhitnije oštećenje u svojoj opštini“, „Napravi prijavu za njega“, „Otpremi vožnju“, „Nađi koja oštećenja su automatski prijavljena“)
- [ ] Upitnik: SUS (System Usability Scale, 10 pitanja) + 3 otvorena pitanja (šta je korisno, šta fali, da li bi koristili)
- [ ] Merenja: uspešnost zadataka, vreme, SUS skor
- [ ] Rezultati i zaključci → DESCRIPTION.md §9; lista poboljšanja (bez obaveze implementacije)
- [ ] Završna prezentacija

---

## Rizici

| Rizik | Verovatnoća | Uticaj | Mera |
|---|---|---|---|
| Model loše radi na našim ulicama (domen RDD2022 ≠ Niš) | srednja | visok | Podskup sličnih zemalja; dotreniranje sa sopstvenim kadrovima; demo uvek ima i mock režim |
| Trening traje predugo / nema GPU | srednja | srednji | Colab/Kaggle besplatni GPU; nano model; manji podskup (`--max-images`). Ako Colab ne dodeli GPU (dešava se) ili ne bude dovoljan za konačni trening: Nikolin računar sa AMD RX 6800 XT pod Linux-om, preko ROCm-a (`ml/README.md`, opcija C; `ml/train.py` radi isto kao na Colab-u) |
| Sinhronizacija videa i telemetrije | srednja | srednji | `video_offset_s`; za demo simulator generiše telemetriju usklađenu sa videom |
| `/record` ne bude spreman na vreme za snimanje | srednja | srednji | Rezerva: običan video + simulirana telemetrija duž stvarne ulice sa udarima u sekundama sa snimka; lokacije su tada približne, a to se otvoreno navodi na odbrani |
| Snimanje ne radi na nekom telefonu (iOS dozvole za senzore, format MediaRecorder-a) | srednja | srednji | Rano testiranje na pravom telefonu (Sprint 3); BE prima i webm i mp4; dovoljan je jedan Android telefon koji radi |
| ngrok: link se menja, ograničenja besplatnog plana (1 agent po nalogu, mesečni prenos) | srednja | nizak | Svaki član koristi svoj nalog i svoj statički domen; laptopovi na istoj mreži/hotspotu, pa je potreban samo jedan tunel; kraći snimci (1–3 min); rezerva `cloudflared` |
| Mreža blokira saobraćaj između dva laptopa (fakultetski Wi-Fi) | srednja | nizak | Hotspot sa telefona za oba laptopa, ili drugi ngrok tunel za BE (varijanta B) |
| Samo 2 test snimka (mali uzorak) | visoka | srednji | Rezultate prikazati kao studiju slučaja, ne kao opštu tačnost; opšta tačnost je mAP na RDD2022 test skupu |
| Nominatim ograničenja/nedostupnost | niska | nizak | Keš, `GEOCODER=none`, ulica „Nepoznata“ |
| Auto-prijava prijavljuje lažne detekcije | srednja | srednji | Uslov potvrde (udar ili 2+ vožnje); status `rejected`; pragovi u `config.py` |
| Paralelne izmene ugovora | srednja | srednji | ARCHITECTURE.md prvo + changelog; kratki dogovor pre svake promene |
| Kašnjenje zbog praznika i ispita | visoka | srednji | Mock-first pristup: svaki sprint ima radnu verziju |
