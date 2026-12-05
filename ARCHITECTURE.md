# ARCHITECTURE.md – arhitektura i API ugovor (RupAI)

> **Ovo je ugovor između BE i FE.** Ko menja endpoint, polje, enum, format telemetrije ili env promenljivu, prvo menja ovaj fajl, pa onda kod, i upisuje red u [Changelog ugovora](#11-changelog-ugovora).
> Ako se kod i ovaj dokument razlikuju, to je bag i ispravlja se odmah.

**Verzija ugovora:** `0.4.1` (nacrt; implementirano: health, stats, oštećenja i prijave, vožnje, detekcija na slici)

Oznake statusa za svaki endpoint: 🟡 planirano · 🔵 u izradi · 🟢 implementirano i testirano · ⚪ opciono (ako ostane vremena)

---

## 1. Pregled sistema

```mermaid
flowchart LR
    subgraph Ulaz["Ulaz: vožnja = video + telemetrija"]
        PH[Telefon u vozilu<br/>/record preko ngrok HTTPS]
        V[video .webm/.mp4]
        T[telemetry.json<br/>GPS ~1 Hz + akcelerometar ~50 Hz]
        SIM[rezerva: tools/simulate_trip.py] -.generiše.-> T
        PH --> V & T
    end

    subgraph FE["Frontend (React + Vite)"]
        MAP[Mapa oštećenja]
        TRIPS[Vožnje / upload]
        DET[Detalj oštećenja + prijava]
    end

    subgraph BE["Backend (FastAPI)"]
        API[REST API /api]
        PIPE[Pipeline obrade vožnje<br/>BackgroundTasks]
        YOLO[Detektor<br/>YOLO / mock]
        FUS[Fuzija senzora]
        CL[Klasterovanje]
        SC[Ocena ozbiljnosti i prioriteta]
        GEO[Geokodiranje<br/>Nominatim / none]
        REP[Prijave<br/>šablon + pravilo za auto-prijavu]
        DB[(SQLite)]
        FS[(data/: upload-ovi, kadrovi)]
    end

    V & T --> TRIPS -->|multipart| API
    API --> PIPE --> YOLO --> FUS --> CL --> GEO --> SC --> REP --> DB
    PIPE --> FS
    MAP & DET -->|JSON| API
    API --> REP
    API --> DB
```

**Komponente ukratko**

| Komponenta | Tehnologija | Odgovornost |
|---|---|---|
| Frontend | React 18, Vite, TypeScript, react-router, react-leaflet (OSM) | Upload vožnje, mapa sa oštećenjima, lista prioriteta, detalj, prijava |
| API | FastAPI | REST endpointi, validacija, posluživanje slika (`/media`) |
| Pipeline | Python, OpenCV | Uzorkovanje kadrova, poziv detektora, fuzija, klasterovanje, bodovanje, auto-prijava |
| Detektor | Ultralytics YOLO (nano), fine-tune na RDD2022 | Bounding box + klasa + pouzdanost po kadru |
| Baza | SQLite preko SQLModel | Vožnje, detekcije, oštećenja |
| Geokodiranje | Nominatim (OSM) reverse, sa kešom | Ulica, gradska opština, tip puta |
| Prijave | Python šablon (f-string), bez spoljnih servisa | Deterministički tekst prijave; automatska prijava kad su ispunjeni uslovi (§8.6) |

---

## 2. Tok obrade jedne vožnje

```mermaid
sequenceDiagram
    participant FE
    participant API
    participant BG as Pipeline (pozadina)
    participant DB
    FE->>API: POST /api/trips (video, telemetry, name)
    API->>DB: Trip(status=processing)
    API-->>FE: 202 {trip}
    API->>BG: process_trip(trip_id)
    loop dok status == processing
        FE->>API: GET /api/trips/{id}  (na 2 s)
        API-->>FE: {status, progress}
    end
    BG->>DB: Detection[], Damage[] (novi/ažurirani), Trip(status=done)
    FE->>API: GET /api/damages
```

Koraci u `services/pipeline.py::process_trip` (svaki korak je čista funkcija iz navedenog modula):

1. **Učitavanje i validacija telemetrije** (`sensors.parse_telemetry`). Proverava se format iz [§5](#5-format-telemetrije-ulaz), a uzorci se sortiraju po `t`.
2. **Detekcija udara** (`sensors.detect_shocks`):
   - `a = sqrt(x² + y² + z²)` – intenzitet ne zavisi od orijentacije telefona;
   - `a_dyn = a − medijana(a, prozor 1 s)` – uklanja gravitaciju i sporu promenu;
   - pik gde je `|a_dyn| > SHOCK_THRESHOLD_MS2`; pikovi bliži od 0,3 s spajaju se u jedan → `Shock(t, magnitude_ms2)`.
3. **Uzorkovanje kadrova** (`pipeline.sample_frames`): uzima se `SAMPLE_FPS` kadrova u sekundi (prvi kadar na ili posle svakog trenutka 0, 0,5, 1,0 … s; posle pauze u snimku ne nastaje „rafal“ kadrova). Vreme kadra se čita iz videa (`CAP_PROP_POS_MSEC`), a ne računa iz rednog broja kadra, jer snimak iz browser-a ima promenljiv broj kadrova u sekundi. Kadar se preskače ako je brzina (interpolirana iz GPS-a) manja od `MIN_SPEED_MPS`, jer vozilo stoji i ponavlja isti prizor.
4. **Detekcija na kadru** (`detector.detect(frame)`) → lista `(damage_class, confidence, bbox)`. Zadržavaju se detekcije sa `confidence ≥ DETECTION_CONF`.
5. **Fuzija** (`fusion.locate_detection`) za svaku detekciju u trenutku `t`:
   - kamera vidi oštećenje **ispred** vozila, pa se procenjuje kada će ga vozilo preći: `t_hit = t + LOOKAHEAD_M / max(speed, 1)`;
   - traži se udar u prozoru `[t, t + SHOCK_WINDOW_S]` najbliži `t_hit`. Ako postoji, detekcija je `confirmed = true`, lokacija je GPS u trenutku udara, a `shock_ms2` je jačina udara;
   - ako udara nema, lokacija je GPS interpoliran u `t_hit`, a `confirmed = false` (vozač je možda zaobišao rupu, a pukotine često ne daju udar).
6. **Klasterovanje** (`clustering.assign`): za svaku lociranu detekciju traži se najbliže postojeće `Damage` iste grupe (`pothole` ili `crack`) na rastojanju ≤ `CLUSTER_RADIUS_M` (haversine). Ako ga ima, detekcija se pripaja i centroid se ažurira kao težinska sredina (težina = `confidence`). Ako ga nema, pravi se novo `Damage`. Oštećenja u statusu `fixed` se ne uzimaju u obzir (oštećenje na istom mestu je novo), a `rejected` se uzimaju (da se ista lažna detekcija ne bi ponovo pojavila kao novo oštećenje).
7. **Geokodiranje** (`geocoding.reverse`): samo za **nova** oštećenja (ulica, opština, tip puta; tip puta treba za prioritet). Keš po koordinatama zaokruženim na 4 decimale (~10 m). Nominatim dozvoljava najviše 1 zahtev u sekundi. Zahtev: `format=jsonv2`, `zoom=17`, `accept-language=sr-Latn`. Ulica je `address.road`; opština je `address.city_district` ili `address.suburb` bez prefiksa „Gradska opština “ (npr. „Medijana“); `road_type` iz `type` kad je `category = highway` (`motorway`/`trunk`/`primary` → `primary`, `*_link` kao put koji povezuje, `living_street`/`unclassified` → `residential`, ostali putevi → `other`, van puta → `unknown`). Ako Nominatim ne odgovori, polja ostaju prazna (`road_type = unknown`) i vožnja se normalno završava. Delovi puta bez imena u OSM-u (npr. raskrsnice) daju `street = null`.
8. **Bodovanje** (`scoring.severity`, `scoring.priority`): ponovo se računa za svako dodirnuto `Damage`, po formulama iz [§8](#8-ai-logika-i-parametri).
9. **Automatska prijava** (`reports.should_auto_report`, `reports.build_report`): za svako dodirnuto `Damage` u statusu `new` koje ispunjava uslove iz [§8.6](#86-prijave-nadležnima) pravi se tekst prijave, status prelazi u `reported`, a `report_auto = true`.
10. **Isečak kadra**: kadar sa nacrtanim bbox-om čuva se kao `data/frames/{detection_id}.jpg`. `Damage.best_detection_id` pokazuje na detekciju sa najvećim `confidence × area_ratio`.
11. **Promašaji** (`clustering.looked_at`): mesta u koja je kamera gledala (za svaki obrađen kadar tačka `LOOKAHEAD_M` ispred vozila) porede se sa poznatim aktivnim oštećenjima (`new`, `reported`, `in_repair`) koja ova vožnja nije videla. Oštećenje na ≤ `PASS_RADIUS_M` od neke takve tačke dobija `missed_trips += 1`; oštećenje koje je vožnja videla dobija `missed_trips = 0`. Sa `missed_trips ≥ FIXED_SUGGEST_MISSES` oštećenje je `fixed_suggested` („verovatno popravljeno“). Status se **ne** menja sam, odluka je na dispečeru.
12. `Trip.status = done` i upis statistike (uključujući `auto_reported_count`). Ako bilo koji korak pukne: `status = failed`, a `error` dobija poruku.

---

## 3. Struktura koda

```
backend/
  app/
    main.py              FastAPI app, CORS, uključivanje routera, /media static
    config.py            Settings (env) + konstante algoritama (§8, §9)
    db.py                engine, get_session(), create_db()
    models.py            SQLModel tabele: Trip, Detection, Damage (+ enumi)
    schemas.py           Pydantic modeli odgovora/zahteva (ono što ide preko API-ja)
    routers/
      trips.py           /api/trips...
      damages.py         /api/damages... (+ report)
      misc.py            /api/health, /api/stats, /api/detect
    services/
      detector.py        Detector protokol, YoloDetector, MockDetector, get_detector(), detect_image()
      sensors.py         parse_telemetry, interpolate_gps, detect_shocks
      fusion.py          locate_detection
      clustering.py      haversine_m, assign
      scoring.py         severity, severity_level, priority
      geocoding.py       reverse (Nominatim/none) + keš
      reports.py         build_report (šablon), should_auto_report (pravilo)
      pipeline.py        process_trip, sample_frames
  tools/
    seed.py              puni bazu demo oštećenjima po Nišu (za FE razvoj); --reset prazni bazu, uploads/ i frames/
    seed_route.json      ruta kroz ulice iz seed-a (OSRM); demo vožnje voze njene delove i dobijaju telemetriju (rutu na mapi)
    smoke.py             otpremi vožnju iz sample_data, sačeka obradu, ispiše rezultat + precision/recall (§5.1)
    simulate_trip.py     generiše telemetry.json duž rute: --route, --duration, --hits (sekunde prelaska preko rupa), --speed (vozi samo početni deo rute)
    export_trip.py       kopira vožnju iz baze (video + telemetrija) u sample_data/trips/<ime> da postane test vožnja
  ml/
    README.md            kako se trenira i evaluira
    prepare_rdd2022.py   stats (tabela + grafik po zemlji/klasi) i build: RDD2022 (Pascal VOC XML) → YOLO format, podskup, podela train/val/test po blokovima; piše data.yaml u izlazni folder
    train.py             dotreniranje + evaluacija na test podeli → runs/<ime>/test_metrics.json
    train.ipynb          Colab notebook: preuzimanje skupa, priprema, train.py, prikaz rezultata
    requirements.txt     samo za trening (ultralytics)
    datasets/, runs/     lokalno, nisu u git-u
  weights/best.pt
  tests/                 test_sensors.py, test_fusion.py, test_clustering.py, test_scoring.py, test_detector.py, test_api.py, test_pipeline.py, test_recording.py, …
  requirements.txt       server u mock režimu i testovi
  requirements-yolo.txt  + Ultralytics i PyTorch (CPU) za DETECTOR=yolo
  .env.example
frontend/
  src/
    api/client.ts        sve fetch funkcije
    api/types.ts         TS tipovi = §6/§7 ovog dokumenta
    hooks/useFetch.ts
    pages/MapPage.tsx        /
    pages/DamagePage.tsx     /damages/:id
    pages/TripsPage.tsx      /trips
    pages/TripPage.tsx       /trips/:id
    pages/DetectPage.tsx     /detect   (test modela na jednoj slici)
    pages/RecordPage.tsx     /record   (snimanje telefonom, §10.1)
    recording/useCamera.ts   getUserMedia + MediaRecorder
    recording/useSensors.ts  Geolocation.watchPosition + devicemotion → telemetry v1
    components/              DamageMarker, DamageList, Filters, BBoxImage, ReportCard, StateMessage (prazna stanja i greške), TopStreets, StatusBadge, ...
    labels.ts            prevodi enum vrednosti na srpski
  public/manifest.webmanifest  PWA: naziv, ikonica, display: fullscreen, orijentacija landscape
  vite.config.ts         proxy: /api i /media → BACKEND_URL (loadEnv; changeOrigin, header ngrok-skip-browser-warning); server.host true; server.allowedHosts za ngrok/cloudflare
sample_data/
  routes/*.json          rute kroz Niš (lista tačaka [lat, lon]) – ulaz za simulate_trip
  trips/<ime>/
    video.webm|mp4       naš snimak (NIJE u git-u)
    telemetry.json       §5
    ground_truth.json    §5.1
```

---

## 4. Konvencije

- **Bazni URL:** `http://localhost:8000`. Svi endpointi su pod `/api`, a statički fajlovi pod `/media`.
- **JSON:** `snake_case`; `null` za nepoznato (polje se ne izostavlja).
- **Vreme:** ISO 8601 u UTC (`2026-12-05T10:00:00Z`). U telemetriji je `t` u **sekundama od početka videa** (float).
- **Koordinate:** WGS84, `lat`/`lon` u decimalnim stepenima. Rute se šalju kao `[[lat, lon], ...]`.
- **Bounding box:** `[x, y, w, h]`, normalizovano na 0–1 u odnosu na dimenzije slike; `(x, y)` je gornji levi ugao.
- **Slike:** API vraća relativni URL (`/media/frames/42.jpg`). FE ga koristi direktno, jer ga Vite proxy prosleđuje.
- **Greške:** FastAPI format `{"detail": "Poruka na srpskom"}`. Kodovi: `400` loš ulaz, `404` ne postoji, `409` konflikt stanja (npr. vožnja još nije obrađena), `422` validacija (automatski).
- **Paginacija:** nema. Za MVP je dovoljno nekoliko stotina oštećenja.

---

## 5. Format telemetrije (ulaz)

Fajl `telemetry.json`, koji šalje FE uz video. Isti format proizvodi `tools/simulate_trip.py`, a u budućnosti i telefon.

```json
{
  "version": 1,
  "source": "simulator",
  "started_at": "2026-12-05T10:00:00Z",
  "gps": [
    { "t": 0.0, "lat": 43.32090, "lon": 21.89580, "speed_mps": 8.3, "accuracy_m": 5.0 },
    { "t": 1.0, "lat": 43.32097, "lon": 21.89585, "speed_mps": 8.4, "accuracy_m": 5.0 }
  ],
  "accel": [
    { "t": 0.00, "x": 0.12, "y": 0.30, "z": 9.79 },
    { "t": 0.02, "x": 0.10, "y": 0.28, "z": 9.83 }
  ]
}
```

| Polje | Obavezno | Opis |
|---|---|---|
| `version` | da | uvek `1` |
| `source` | ne | `phone` (snimljeno na `/record`) \| `simulator` – samo informativno |
| `started_at` | da | apsolutno vreme početka (za `Detection.seen_at`) |
| `gps[]` | da, ≥ 2 | ~1 Hz; `speed_mps` opciono (ako ga nema, računa se iz pozicija) |
| `accel[]` | ne | ~50 Hz, m/s², **sa** gravitacijom. Bez njega nema potvrde udarom (`confirmed` je uvek `false`) |

**Odakle telemetrija za naše snimke** (jedno od dva):
1. **Snimljena telefonom** na stranici `/record` (§10.1): video i senzori nastaju u istom browser-u, sa istim satom, pa je `t = 0` tačno trenutak početka video snimka i `video_offset_s = 0`. `source: "phone"`.
2. **Simulirana (rezerva)** za običan video bez senzora: `tools/simulate_trip.py --route sample_data/routes/<ulica>.json --duration <trajanje videa u s> --hits 12.4,37.9` pravi GPS duž ulice ravnomernom brzinom i udare u sekundama u kojima auto na snimku prelazi preko rupe (određene gledanjem videa), sa `source: "simulator"`. Lokacije su tada približne (±10–20 m), što je za MVP prihvatljivo.

Sinhronizacija: `t = 0` je prvi kadar videa. Ako telemetrija kasni ili žuri u odnosu na video, upload prima `video_offset_s` (vidi [§7.1](#71-vožnje)), pa se računa `t_video = t_telemetry + video_offset_s`.

### 5.1 `ground_truth.json` (ručno popisana oštećenja u test videu)

Nije deo API-ja. Koristi ga samo `tools/smoke.py` za merenje tačnosti na našim snimcima.

```json
{
  "video": "video.mp4",
  "annotator": "Jovan",
  "damages": [
    { "id": "r1", "damage_class": "pothole", "t_from": 11.0, "t_to": 12.6, "note": "desna traka, kod broja 15" },
    { "id": "r2", "damage_class": "alligator_crack", "t_from": 30.2, "t_to": 33.0, "note": "" }
  ]
}
```

- `t_from`–`t_to`: interval (s u videu) u kom se oštećenje jasno vidi u kadru.
- Poređenje se radi **po vremenu**, ne po GPS-u, jer simulirana telemetrija ima približne lokacije. Oštećenje iz baze se poklapa sa `r1` ako bar jedna njegova detekcija iz te vožnje ima `t` u `[t_from − 0,5, t_to + 0,5]` i istu grupu (rupa ili pukotina).
- `smoke.py` ispisuje: **TP** (poklopljena), **FP** (oštećenja koja ne odgovaraju nijednoj stavci iz ground truth-a), **FN** (propuštena), precision = TP/(TP+FP), recall = TP/(TP+FN). Isto se računa posebno za auto-prijavljena oštećenja.

---

## 6. Model podataka

### 6.1 Enumi

| Enum | Vrednosti (u JSON-u) | Srpski (UI) |
|---|---|---|
| `DamageClass` | `longitudinal_crack` (RDD D00), `transverse_crack` (D10), `alligator_crack` (D20), `pothole` (D40) | uzdužna pukotina, poprečna pukotina, mrežasta pukotina, udarna rupa |
| `DamageGroup` (izvedeno) | `pothole` ← {pothole}; `crack` ← ostale tri | rupa, pukotina |
| `SeverityLevel` | `low` (< 35), `medium` (35–65), `high` (> 65) | niska, srednja, visoka |
| `DamageStatus` | `new`, `reported`, `in_repair`, `fixed`, `rejected` | novo, prijavljeno, u popravci, popravljeno, odbačeno (lažna detekcija) |
| `TripStatus` | `processing`, `done`, `failed` | u obradi, obrađeno, greška |
| `RoadType` | `primary`, `secondary`, `tertiary`, `residential`, `other`, `unknown` | iz OSM `highway` taga |

### 6.2 Tabele (SQLModel)

**Trip**

| Polje | Tip | Napomena |
|---|---|---|
| id | int PK | |
| name | str | korisnički naziv, podrazumevano „Vožnja #id“ |
| status | TripStatus | |
| progress | float 0–1 | udeo obrađenih kadrova |
| created_at | datetime | |
| started_at | datetime | iz telemetrije |
| video_path, telemetry_path | str | relativno u `data/uploads/{id}/` |
| video_offset_s | float | podrazumevano 0 |
| duration_s | float \| null | |
| distance_m | float \| null | zbir haversine rastojanja GPS tačaka |
| frames_processed | int | |
| detections_count | int | |
| confirmed_count | int | detekcije potvrđene udarom |
| shocks_count | int | svi detektovani udari |
| new_damages_count | int | |
| auto_reported_count | int | oštećenja automatski prijavljena tokom ove obrade |
| error | str \| null | |

**Detection** – jedan nalaz na jednom kadru

| Polje | Tip | Napomena |
|---|---|---|
| id | int PK | |
| trip_id | FK Trip | |
| damage_id | FK Damage | dodeljuje klasterovanje |
| t | float | sekunda u videu |
| seen_at | datetime | `started_at + t` |
| lat, lon | float | nakon fuzije |
| damage_class | DamageClass | |
| confidence | float | YOLO |
| bbox_x, bbox_y, bbox_w, bbox_h | float | normalizovano |
| area_ratio | float | `bbox_w * bbox_h` |
| speed_mps | float | |
| confirmed | bool | postoji udar u prozoru |
| shock_ms2 | float \| null | |
| image_path | str | `frames/{id}.jpg` |

**Damage** – jedinstveno fizičko oštećenje (klaster detekcija)

| Polje | Tip | Napomena |
|---|---|---|
| id | int PK | |
| lat, lon | float | centroid |
| damage_class | DamageClass | najčešća klasa u klasteru (pri jednakom broju veća pouzdanost) |
| status | DamageStatus | podrazumevano `new` |
| severity_score | float 0–100 | §8.3 |
| severity_level | SeverityLevel | |
| priority_score | float 0–100 | §8.4 |
| detections_count | int | |
| trips_count | int | broj različitih vožnji koje su ga videle |
| confirmed | bool | bar jedna detekcija potvrđena udarom |
| max_confidence | float | |
| max_area_ratio | float | |
| max_shock_ms2 | float \| null | |
| street, district | str \| null | iz geokodiranja |
| road_type | RoadType | |
| first_seen_at, last_seen_at | datetime | |
| best_detection_id | FK Detection | za sliku |
| report_text | str \| null | poslednja generisana prijava (§8.6) |
| report_created_at | datetime \| null | |
| report_auto | bool | `true` ako je prijavu napravio sistem po pravilu, `false` ako ju je pokrenuo korisnik |
| updated_at | datetime | |
| confidence_sum | float | interno (ne ide u API): težina centroida pri klasterovanju, zbir `confidence` detekcija |
| missed_trips | int | uzastopne vožnje (posle poslednje detekcije) čija je kamera gledala u to mesto, a model ga nije video (§2, korak 11) |

---

## 7. REST API

### 7.0 Zajednički objekti odgovora

`TripOut`
```json
{
  "id": 3,
  "name": "Bulevar Nemanjića – jutro",
  "status": "done",
  "progress": 1.0,
  "created_at": "2026-12-05T10:05:12Z",
  "started_at": "2026-12-05T10:00:00Z",
  "duration_s": 124.5,
  "distance_m": 1830.2,
  "frames_processed": 236,
  "detections_count": 17,
  "confirmed_count": 6,
  "shocks_count": 9,
  "new_damages_count": 5,
  "auto_reported_count": 1,
  "error": null
}
```

`DamageOut`
```json
{
  "id": 12,
  "lat": 43.31877,
  "lon": 21.90102,
  "damage_class": "pothole",
  "status": "new",
  "severity_score": 72.4,
  "severity_level": "high",
  "priority_score": 68.1,
  "detections_count": 4,
  "trips_count": 2,
  "confirmed": true,
  "max_confidence": 0.81,
  "max_shock_ms2": 7.9,
  "street": "Bulevar Nemanjića",
  "district": "Medijana",
  "road_type": "secondary",
  "report_auto": true,
  "missed_trips": 0,
  "fixed_suggested": false,
  "first_seen_at": "2026-12-01T09:12:44Z",
  "last_seen_at": "2026-12-05T10:01:03Z",
  "image_url": "/media/frames/88.jpg"
}
```

`DetectionOut`
```json
{
  "id": 88,
  "trip_id": 3,
  "damage_id": 12,
  "t": 63.5,
  "seen_at": "2026-12-05T10:01:03Z",
  "lat": 43.31878,
  "lon": 21.90100,
  "damage_class": "pothole",
  "confidence": 0.81,
  "bbox": [0.42, 0.61, 0.12, 0.08],
  "area_ratio": 0.0096,
  "speed_mps": 9.1,
  "confirmed": true,
  "shock_ms2": 7.9,
  "image_url": "/media/frames/88.jpg"
}
```

### 7.1 Vožnje

| Status | Metoda | Putanja | Opis |
|---|---|---|---|
| 🟢 | POST | `/api/trips` | Upload vožnje i pokretanje obrade |
| 🟢 | GET | `/api/trips` | Lista vožnji (najnovije prve) |
| 🟢 | GET | `/api/trips/{id}` | Detalj vožnje sa rutom |
| 🟢 | GET | `/api/trips/{id}/detections` | Sve detekcije u vožnji |

**POST `/api/trips`**: `multipart/form-data`

| Polje | Tip | Obavezno |
|---|---|---|
| `video` | fajl `.mp4` / `.mov` / `.webm` (≤ 300 MB) | da |
| `telemetry` | fajl `.json` (§5) | da |
| `name` | string | ne |
| `video_offset_s` | float | ne (0) |

Odgovor `202 Accepted`: `TripOut` sa `status: "processing"`.
Greške: `400` ako video nije `.mp4`/`.mov`/`.webm` ili je prazan, ili telemetrija nije validna (`detail` kaže šta fali); `413` ako je video veći od 300 MB ili telemetrija veća od 50 MB. Kod greške se vožnja ne pravi.

Ako server bude ponovo pokrenut dok je vožnja u obradi, pri startu ona dobija `status: "failed"` i `error` sa porukom da je treba otpremiti ponovo. Neuspela obrada ne ostavlja delimične detekcije ni oštećenja.

**GET `/api/trips`** → `200 TripOut[]`

**GET `/api/trips/{id}`** → `200`: `TripOut` + polje
```json
{ "route": [[43.3209, 21.8958], [43.3210, 21.8959]] }
```
(GPS tačke, proređene na najviše 500)

**GET `/api/trips/{id}/detections`** → `200 DetectionOut[]` (sortirano po `t`). `409` ako je `status != done` (`detail`: „Vožnja je još u obradi“ ili „Obrada vožnje nije uspela“).

### 7.2 Oštećenja

| Status | Metoda | Putanja | Opis |
|---|---|---|---|
| 🟢 | GET | `/api/damages` | Lista sa filterima, sortirana po prioritetu |
| 🟢 | GET | `/api/damages/{id}` | Detalj sa detekcijama i prijavom |
| 🟢 | PATCH | `/api/damages/{id}` | Promena statusa |
| 🟢 | POST | `/api/damages/{id}/report` | Ručno generisanje prijave (šablon) |

**GET `/api/damages`**: query parametri (svi opcioni):

| Parametar | Primer | Opis |
|---|---|---|
| `status` | `new,reported` | lista odvojena zarezom; podrazumevano svi osim `fixed` i `rejected` |
| `damage_class` | `pothole` | lista odvojena zarezom |
| `min_severity` | `35` | `severity_score ≥` |
| `confirmed` | `true` | samo potvrđena udarom |
| `district` | `Palilula` | tačno poklapanje |
| `fixed_suggested` | `true` | samo „verovatno popravljena“ (`missed_trips ≥ FIXED_SUGGEST_MISSES`, status aktivan) |
| `sort` | `priority` | `priority` (podr.) \| `severity` \| `last_seen` |
| `limit` | `200` | podr. 500, najviše 5000 |

→ `200 DamageOut[]`. Nepoznata vrednost u `status` ili `damage_class` → `400` (`detail` kaže koje vrednosti su dozvoljene); nepoznat `sort` → `422`.

**GET `/api/damages/{id}`** → `200`: `DamageOut` + polja
```json
{
  "detections": [ /* DetectionOut[] sortirano po seen_at */ ],
  "report": { "text": "…", "created_at": "2026-12-05T11:00:00Z" }
}
```
(`report` je `null` ako prijava još nije generisana)

**PATCH `/api/damages/{id}`**: telo `{"status": "reported"}` → `200 DamageOut`. Status `fixed` ili `rejected` sklanja oštećenje sa podrazumevane mape.

**POST `/api/damages/{id}/report`**: bez tela → `200`
```json
{ "damage_id": 12, "text": "Predmet: Prijava oštećenja kolovoza – Bulevar Nemanjića …", "created_at": "…", "auto": false }
```
Za dispečera koji želi prijavu i za oštećenje koje nije prešlo prag za automatsku. Tekst se pravi po šablonu iz §8.6 i čuva u `Damage.report_text`, uz `report_auto = false`. Ako je status bio `new`, prelazi u `reported`. Ponovni poziv regeneriše tekst sa svežim podacima (status `reported`/`in_repair` se ne menja). `409` ako je status `fixed` ili `rejected` (`detail`: „Za popravljeno ili odbačeno oštećenje se ne pravi prijava“).

### 7.3 Ostalo

| Status | Metoda | Putanja | Opis |
|---|---|---|---|
| 🟢 | GET | `/api/health` | Stanje i režimi rada |
| 🟢 | GET | `/api/stats` | Zbirna statistika (kartice na mapi) |
| 🟢 | POST | `/api/detect` | Detekcija na jednoj slici (demo i test modela) |

**GET `/api/health`** → `{"status": "ok", "version": "0.1.0", "detector": "mock", "geocoder": "none", "auto_report": true}`

**GET `/api/stats`** →
```json
{
  "trips_total": 4,
  "damages_total": 37,
  "by_class": { "pothole": 14, "longitudinal_crack": 9, "transverse_crack": 6, "alligator_crack": 8 },
  "by_severity": { "low": 15, "medium": 13, "high": 9 },
  "by_status": { "new": 30, "reported": 5, "in_repair": 1, "fixed": 1, "rejected": 0 },
  "top_streets": [ { "street": "Bulevar Nemanjića", "district": "Medijana", "count": 6, "avg_severity": 58.1 } ]
}
```
`by_*` broje sva oštećenja (sve ključeve, i sa 0). `top_streets`: najviše 5 ulica sa najviše **aktivnih** oštećenja (statusi `new`, `reported`, `in_repair`; bez onih bez ulice), pa po prosečnoj ozbiljnosti.

**POST `/api/detect`**: `multipart/form-data`, polje `image` (jpg/png) →
```json
{
  "width": 1280, "height": 720,
  "detections": [ { "damage_class": "pothole", "confidence": 0.77, "bbox": [0.41, 0.58, 0.14, 0.09] } ],
  "inference_ms": 84
}
```
FE crta okvire preko slike. Ništa se ne upisuje u bazu. `bbox` je `[x, y, w, h]` normalizovan, `(x, y)` gornji levi ugao (isto kao u `DetectionOut`); vraćaju se samo detekcije sa `confidence ≥ DETECTION_CONF`. `inference_ms` je vreme samog modela (bez prijema i dekodiranja slike).
Greške: `400` „Slika mora biti .jpg ili .png“ (po ekstenziji imena fajla), `400` „Fajl nije ispravna slika“, `413` „Slika je veća od 20 MB“.
U `mock` režimu svaka slika dobija jednu izmišljenu udarnu rupu koja zavisi samo od bajtova slike (ista slika → isti odgovor), da bi FE imao šta da crta bez modela.

### 7.4 Statički fajlovi

`GET /media/frames/{id}.jpg` služi isečke kadrova iz `backend/data/frames/`. Javan je **samo** taj folder: baza i otpremljeni video snimci se ne služe (aplikacija je preko ngrok-a dostupna svakome ko ima link).

---

## 8. AI logika i parametri

Sve konstante su u `app/config.py`. Početne vrednosti se kalibrišu u fazi 4, a promene i rezultati se beleže u DESCRIPTION.md.

### 8.1 Detektor

| Parametar | Početna vrednost | Opis |
|---|---|---|
| `DETECTOR` | `mock` | `mock` \| `yolo` |
| `MODEL_PATH` | `weights/best.pt` | |
| `DETECTION_CONF` | `0.25` | min. pouzdanost (blizu najboljeg F1 modela na test podeli, 0,22; zašto ne više: DESCRIPTION.md §8.4) |
| `IMG_SIZE` | `640` | ulaz modela |
| `SAMPLE_FPS` | `2` | kadrova po sekundi videa |

`MockDetector`: pravi se po vožnji kao `MockDetector(seed=trip_id, shock_times=[...])` i ne gleda sliku. Za kadrove 0,5–1,5 s **pre** svakog udara vraća `pothole` sa pouzdanošću 0,5–0,9, pa fuzija ima šta da potvrdi. Na ostalim kadrovima sa verovatnoćom ~3 % vraća neku pukotinu. Sve je determinističko (seed), pa testovi daju uvek isti rezultat. Omogućava ceo tok bez modela. `YoloDetector` ignoriše `shock_times`.

### 8.2 Senzori i fuzija

| Parametar | Početna vrednost | Opis |
|---|---|---|
| `SHOCK_THRESHOLD_MS2` | `3.0` | prag za `|a_dyn|` |
| `SHOCK_MERGE_S` | `0.3` | spajanje bliskih pikova |
| `SHOCK_WINDOW_S` | `3.0` | koliko posle detekcije tražimo udar |
| `LOOKAHEAD_M` | `8.0` | procena udaljenosti oštećenja ispred vozila u kadru |
| `MIN_SPEED_MPS` | `1.0` | ispod ovoga se kadrovi preskaču |

### 8.3 Ozbiljnost (`severity_score`, 0–100)

```
class_w  = {pothole: 1.0, alligator_crack: 0.7, transverse_crack: 0.5, longitudinal_crack: 0.4}[damage_class]
size     = clamp(max_area_ratio / 0.05, 0, 1)           # bbox od 5 % kadra ili veći = maksimum
shock    = clamp((max_shock_ms2 − 3) / 7, 0, 1)          # 0 ako nema udara; 10 m/s² = maksimum
confirm  = clamp((trips_count − 1) / 3, 0, 1)            # 1 vožnja = 0, 4+ vožnje = 1

severity = 100 × (0.35·class_w + 0.30·size + 0.25·shock + 0.10·confirm)
```

### 8.4 Prioritet popravke (`priority_score`, 0–100)

```
road_w   = {primary: 1.0, secondary: 0.85, tertiary: 0.7, residential: 0.55, other/unknown: 0.5}[road_type]
priority = severity × (0.6 + 0.4·road_w)
```
Tip puta je zamena za prometnost ulice, jer stvarni podaci o saobraćaju nisu dostupni.

### 8.5 Klasterovanje

| Parametar | Početna vrednost | Opis |
|---|---|---|
| `CLUSTER_RADIUS_M` | `10.0` | max. rastojanje detekcije od centroida |

Algoritam: inkrementalno pohlepno dodeljivanje najbližem centroidu iste grupe (§2, korak 6). Zašto nije DBSCAN, objašnjeno je u DESCRIPTION.md.

### 8.5a Predlog „popravljeno“

| Parametar | Početna vrednost | Opis |
|---|---|---|
| `PASS_RADIUS_M` | `10.0` | koliko blizu mesta u koje je kamera gledala mora biti oštećenje da bi se vožnja računala kao prolazak |
| `FIXED_SUGGEST_MISSES` | `2` | posle koliko uzastopnih promašaja je oštećenje „verovatno popravljeno“ |

`fixed_suggested` u `DamageOut` je izvedeno polje: `missed_trips ≥ FIXED_SUGGEST_MISSES` i status je `new`, `reported` ili `in_repair`. Jedan promašaj nije dovoljan, jer model propusti i stvarna oštećenja (senka, drugi ugao, auto ispred). FE može da prikaže oznaku „verovatno popravljeno“ i filter; dispečer potvrđuje sa `PATCH` → `fixed`.

Baza napravljena pre verzije 0.4.0 nema kolonu `missed_trips`: server tada ne startuje i poruka kaže da se pokrene `python -m tools.seed --reset` (podaci su demo i test podaci).

### 8.6 Prijave nadležnima

Bez LLM-a. Tekst prijave je **deterministički**: ista oštećenja uvek daju isti tekst, pa se može testirati poređenjem sa očekivanim stringom.

**Pravilo za automatsku prijavu** (`reports.should_auto_report(damage)`): prijava se pravi kad su **svi** uslovi ispunjeni:

| Uslov | Parametar | Početna vrednost |
|---|---|---|
| uključeno | `AUTO_REPORT_ENABLED` | `true` |
| status je `new` | – | – |
| `severity_score ≥` | `AUTO_REPORT_MIN_SEVERITY` | `65` (tj. nivo `high`) |
| `confirmed == true` **ili** `trips_count ≥` | `AUTO_REPORT_MIN_TRIPS` | `2` |

Drugi uslov postoji da se ne bi prijavljivala lažna detekcija iz jednog kadra: oštećenje mora da potvrdi ili udar, ili još jedna vožnja.

**Šablon** (`reports.build_report(damage)`), sa srpskim nazivima iz enum tabele §6.1:

```
Predmet: Prijava oštećenja kolovoza – {street or "nepoznata ulica"}, {district or "Niš"}

Vrsta oštećenja: {damage_class_sr}
Lokacija: {street}, {district}; koordinate {lat:.5f}, {lon:.5f}
Mapa: https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=19/{lat}/{lon}
Ozbiljnost: {severity_level_sr} ({severity_score:.0f}/100), prioritet {priority_score:.0f}/100
Dokazi: {detections_count} detekcija u {trips_count} vožnji; {"potvrđeno udarom " + max_shock + " m/s²" if confirmed else "bez potvrde udarom"}
Prvi put uočeno: {first_seen_at:%d.%m.%Y.}, poslednji put: {last_seen_at:%d.%m.%Y.}
Fotografija: {image_url}
Preporuka: {recommendation[damage_class][severity_level]}

Prijavu je {"automatski generisao" if auto else "generisao"} sistem RupAI {report_created_at:%d.%m.%Y. %H:%M}.
```

Pojašnjenja: brojevi se slažu po srpskoj množini („1 detekcija u 1 vožnji“, „4 detekcije u 2 vožnje“, „5 detekcija u 5 vožnji“); udar sa jednom decimalom i zarezom („7,9 m/s²“); datumi i vreme po lokalnom vremenu (`Europe/Belgrade`); bez slike „Fotografija: nije dostupna“; `{image_url}` je relativna putanja (`/media/frames/…`).

`recommendation` je mala tabela u `reports.py` (npr. rupa + visoka → „hitna sanacija udarne rupe, privremeno obeležiti mesto“; pukotina + niska → „uvrstiti u plan redovnog održavanja“).

**Slanje:** MVP prijavu ne šalje nikome. Ona se čuva, vidi se na detalju oštećenja i na mapi (status `reported`, oznaka „automatski“), a može se kopirati ili preuzeti kao `.txt`. Slanje mejlom ili integracija sa sistemom grada je dalji rad.

---

## 9. Konfiguracija (env, `backend/.env`)

| Promenljiva | Podrazumevano | Opis |
|---|---|---|
| `DATA_DIR` | `data` | baza, upload-ovi, kadrovi |
| `DATABASE_URL` | `sqlite:///data/rupai.db` | |
| `CORS_ORIGINS` | `http://localhost:5173` | |
| `DETECTOR` | `mock` | §8.1 |
| `MODEL_PATH` | `weights/best.pt` | |
| `DETECTION_CONF` | `0.25` | |
| `SAMPLE_FPS` | `2` | |
| `GEOCODER` | `none` | `none` \| `nominatim` |
| `NOMINATIM_USER_AGENT` | `rupai-student-mvp` | Nominatim zahteva identifikaciju aplikacije |
| `AUTO_REPORT_ENABLED` | `true` | §8.6 |
| `AUTO_REPORT_MIN_SEVERITY` | `65` | §8.6 |
| `AUTO_REPORT_MIN_TRIPS` | `2` | §8.6 |

FE (`frontend/.env.local`, ne ide u git):

| Promenljiva | Podrazumevano | Opis |
|---|---|---|
| `BACKEND_URL` | `http://localhost:8000` | Kuda Vite proxy šalje `/api` i `/media`. Kad je BE na drugom laptopu: njegova IP adresa u mreži ili njegov ngrok link (AGENTS.md §4.6). Čita je samo `vite.config.ts`; kod u browser-u uvek zove relativne putanje `/api/...` |

---

## 10. FE ekrani → API

| Ruta | Ekran | API |
|---|---|---|
| `/` | Mapa: markeri obojeni po ozbiljnosti, filteri (klasa, ozbiljnost, status, potvrđeno), bočna lista „Prioriteti“, kartice sa statistikom | `GET /api/damages`, `GET /api/stats` |
| `/damages/:id` | Slika sa bbox-om, podaci, istorija detekcija, promena statusa, prijava (tekst, oznaka „automatski“, „Generiši prijavu“ ako je nema, kopiraj / preuzmi .txt) | `GET/PATCH /api/damages/{id}`, `POST /api/damages/{id}/report` |
| `/trips` | Lista vožnji + forma za upload (video, telemetrija, naziv, offset), praćenje obrade | `GET/POST /api/trips`, polling `GET /api/trips/{id}` |
| `/trips/:id` | Ruta (polyline) + detekcije na mapi; vremenska linija detekcija i udara | `GET /api/trips/{id}`, `GET /api/trips/{id}/detections` |
| `/detect` | Upload slike → okviri (demo modela) | `POST /api/detect` |
| `/record` | Snimanje vožnje telefonom (mobilni prikaz, §10.1) | `POST /api/trips` |
| (svuda) | Traka sa režimom rada (detektor mock/yolo) | `GET /api/health` |

Boje ozbiljnosti: `low` zelena `#2e7d32`, `medium` narandžasta `#ef6c00`, `high` crvena `#c62828`. Centar mape: Niš `43.3209, 21.8958`, zoom 14.

### 10.1 Snimanje telefonom (`/record`, PWA)

Stranica za telefon u držaču na šoferšajbni. Otvara se preko ngrok HTTPS linka (AGENTS.md §4.5). **Novi endpoint nije potreban**: na kraju se šalje isti `POST /api/trips` kao kod ručnog otpremanja.

**Tok na ekranu**
1. „Dozvoli pristup“ (dugme, jer iOS traži korisnički klik): `DeviceMotionEvent.requestPermission()` (samo iOS), `getUserMedia({video: {facingMode: "environment", width: 1280, height: 720}, audio: false})`, `navigator.geolocation.watchPosition(..., {enableHighAccuracy: true})`.
2. Pregled kamere + status: GPS tačnost (m), da li stižu podaci akcelerometra, uputstvo „telefon položeno, kamera gleda put“.
3. „Start“: `MediaRecorder.start(1000)`; `t0 = performance.now()`; `navigator.wakeLock.request("screen")` da se ekran ne ugasi.
4. Tokom snimanja: brojač vremena, broj GPS tačaka, poslednji jak udar (ako `|a| − 9,81 > 3`, prikaži „udar!“ radi provere senzora).
5. „Stop“: naziv vožnje (podrazumevano datum i vreme) → upload sa progress barom → prelazak na `/trips/{id}`.

**Kako se pravi telemetrija** (`useSensors.ts`)
- `t = (event.timeStamp ili performance.now() − t0) / 1000`, isti sat kao za video, pa sinhronizacija nije potrebna.
- `devicemotion`: `accelerationIncludingGravity.{x,y,z}` → `accel[]` (koliko često browser šalje, obično 50–60 Hz).
- `watchPosition`: `coords.latitude/longitude/speed/accuracy` → `gps[]`. Ako je `speed` `null`, polje se izostavlja i BE ga računa iz pozicija.
- Neki telefoni javljaju poziciju samo kad se promeni. Zato se na startu upisuje poslednja poznata pozicija sa `t = 0`, a ako tokom snimanja 2 s ne stigne nova, ponavlja se poslednja (bez `speed_mps`). Telefon koji stoji tako ima tačku na ~2 s, a u vožnji (~1 Hz) se ništa ne ubacuje.
- `started_at = new Date().toISOString()` u trenutku starta; `source: "phone"`.

**Format videa**: `MediaRecorder` na iOS Safari-ju daje `video/mp4` (H.264), a noviji Chrome/Edge takođe prijavljuju podršku za `video/mp4`, ali u njega upisuju **VP9** kodek (provereno u Edge-u: `.mp4`, VP9, 1280×720, promenljiv FPS). Stariji Chrome daje `video/webm`. BE prima sve to, a OpenCV mora da pročita i VP9 u MP4 kontejneru. Bira se prvi podržan tip iz `["video/mp4", "video/webm;codecs=vp9", "video/webm"]`, uz `videoBitsPerSecond ≈ 2,5 Mbps` (≈ 20 MB po minutu).

**PWA**: samo `manifest.webmanifest` (naziv, ikonica, `display: "fullscreen"`, `orientation: "landscape"`), da se stranica može dodati na početni ekran. **Bez service worker-a**, jer offline rad nije potreban.

**Ograničenja (MVP)**
- Ekran mora ostati upaljen, a stranica u prvom planu: browser ne snima u pozadini.
- Ako se stranica zatvori pre „Stop“, snimak se gubi (nema delimičnog čuvanja).
- Upload ide posle vožnje, preko istog ngrok linka; za duge vožnje (> 5 min) bolje je snimiti više kraćih.

---

## 11. Changelog ugovora

| Datum | Verzija | Autor | Promena |
|---|---|---|---|
| 2026-12-05 | 0.1.0 | Jovan (+AI) | Početni nacrt ugovora: telemetrija v1, Trip/Detection/Damage, endpointi §7 |
| 2026-12-05 | 0.2.0 | Jovan (+AI) | Uklonjen LLM: nema `/api/assistant/chat`, nema `LLM_*` env. Prijava je šablonska (`reports.py`) sa pravilom za automatsku prijavu (§8.6); nova polja `Damage.report_auto`, `Trip.auto_reported_count`; odgovor `/report` ima `auto` umesto `provider`. Geokodiranje je pomereno pre bodovanja (prioritet zavisi od tipa puta) |
| 2026-12-05 | 0.2.1 | Jovan (+AI) | Test vožnje su naši snimci iz Niša: dodat `ground_truth.json` (§5.1), alati `smoke.py` i `import_sensor_logger.py`, opcije za `simulate_trip.py`. API nepromenjen |
| 2026-12-05 | 0.3.0 | Jovan (+AI) | Snimanje telefonom: FE stranica `/record` (PWA, preko ngrok-a, §10.1); `POST /api/trips` prima i `.webm`, limit 300 MB; `source` je `phone` \| `simulator` (uklonjen `sensor_logger` i `import_sensor_logger.py`); novi alat `export_trip.py`; vreme kadra se čita iz videa (VFR) |
| 2026-12-05 | 0.3.1 | Jovan (+AI) | FE i BE mogu biti na različitim laptopima: FE env `BACKEND_URL` za Vite proxy (umesto `VITE_API_BASE`); BE se za to pokreće sa `--host 0.0.0.0` (AGENTS.md §4.6). API nepromenjen |
| 2026-12-05 | 0.3.2 | Nikola (+AI) | `simulate_trip.py` dobio `--speed` (konstantna brzina, vozi se samo početni deo rute), jer je ruta cela ulica, a video kratak. Format telemetrije i API nepromenjeni |
| 2026-12-05 | 0.3.3 | Jovan (+AI) | §10.1 pojašnjenja posle implementacije `/record`: telefon koji stoji dobija ponovljenu poslednju GPS poziciju (na startu `t = 0`, zatim posle 2 s bez nove); Chromium-ov `video/mp4` sadrži VP9 kodek. Format telemetrije i API nepromenjeni |
| 2026-12-05 | 0.3.4 | Nikola (+AI) | Precizirano po implementaciji, bez promene polja: `/media` služi samo `frames/`; `400` za nepoznate vrednosti filtera u `GET /api/damages`, `limit` ≤ 5000; značenje `top_streets`; interno polje `Damage.confidence_sum` |
| 2026-12-05 | 0.3.5 | Nikola (+AI) | Vožnje implementirane; precizirane greške `POST /api/trips` (400 za tip videa, 413 i za telemetriju > 50 MB), poruke za `409`, vožnje prekinute restartom servera prelaze u `failed`, klasterovanje ne pripaja oštećenjima u statusu `fixed`. Polja nepromenjena |
| 2026-12-05 | 0.3.6 | Nikola (+AI) | `POST /api/detect` implementiran: greške `400`/`413`, ponašanje u `mock` režimu, `bbox` kao u `DetectionOut`. `DETECTOR=yolo` traži `requirements-yolo.txt` i `MODEL_PATH`; bez modela server ne startuje (jasna poruka), umesto da vožnje padaju jedna po jedna. Polja nepromenjena |
| 2026-12-05 | 0.3.7 | Nikola (+AI) | Geokodiranje, automatska i ručna prijava implementirani; precizirano: kako se iz Nominatim odgovora čitaju ulica, opština i tip puta (§2, korak 7), množina, lokalno vreme i format brojeva u šablonu prijave (§8.6), poruka za `409` na `/report`. Seed pravi prijave za demo oštećenja (pravilo → automatska; status `reported` → ručna). Polja nepromenjena |
| 2026-12-05 | 0.4.0 | Nikola (+AI) | Opciona stavka „detekcija popravljeno“: novo polje `Damage.missed_trips`, u `DamageOut` nova polja `missed_trips` i `fixed_suggested`, filter `fixed_suggested` u `GET /api/damages`, korak 11 u obradi (§2), parametri u §8.5a. Status se ne menja automatski. Stara baza → poruka da se pokrene `seed --reset` |
| 2026-12-05 | 0.4.1 | Nikola (+AI) | Podrazumevani `DETECTION_CONF` 0,35 → 0,25 posle baznog treninga (E1). U repou je `backend/weights/best.pt` (E1), pa `DETECTOR=yolo` radi odmah; konačni model (E2) ga zamenjuje. API i polja nepromenjeni |
