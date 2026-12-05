# RupAI – Uočavanje Putnih oštećenja uz AI

Projekat za predmet *Inteligentni sistemi* (MAS, Elektronski fakultet u Nišu, 2026/27).
Tim: Nikola Begović, Jovan Banković.

Telefon u vozilu snima put. Model za detekciju objekata (YOLO, treniran na RDD2022) prepoznaje udarne rupe i pukotine, a GPS i akcelerometar potvrđuju nalaz i određuju lokaciju. Nalazi iz više vožnji se spajaju u jedinstvena oštećenja i boduju po ozbiljnosti i prioritetu. Rezultat je mapa sa listom prioriteta, a za ozbiljna i potvrđena oštećenja sistem automatski pravi prijavu nadležnima.

## Struktura

```
backend/      FastAPI server, obrada vožnji, AI pipeline (Python)
frontend/     veb aplikacija: mapa, vožnje, detalj oštećenja, snimanje telefonom (React + Vite)
sample_data/  test vožnje (telemetrija, ručno popisana oštećenja) i rute
```

## Pokretanje

Preduslovi: Python 3.11+, Node.js 20+. GPU nije potreban.
Linux (Debian/Ubuntu): ako `python3 -m venv` javi grešku, `sudo apt install python3-venv`; bez `sudo` isti `.venv` pravi [uv](https://docs.astral.sh/uv/): `uv venv --python 3.12 --seed .venv`.

**Backend** (http://localhost:8000, dokumentacija API-ja na `/docs`)
```bash
cd backend
python -m venv .venv                       # Linux/macOS: python3 -m venv .venv
PY=.venv/Scripts/python                    # Linux/macOS: PY=.venv/bin/python   (PowerShell: koristi .venv\Scripts\python)
$PY -m pip install -r requirements.txt     # za pravi model umesto toga: -r requirements-yolo.txt
cp .env.example .env                       # DETECTOR=yolo za pravi model (weights/best.pt), mock za rad bez modela
$PY -m uvicorn app.main:app --reload --port 8000
```

**Režimi rada** (`backend/.env`)

| Promenljiva | Vrednosti | Značenje |
|---|---|---|
| `DETECTOR` | `mock` (podrazumevano) \| `yolo` | `mock` radi bez modela (izmišljene detekcije, uvek iste); `yolo` koristi istrenirani model `backend/weights/best.pt` i traži `requirements-yolo.txt` |
| `GEOCODER` | `none` (podrazumevano) \| `nominatim` | `nominatim` dodaje ulicu, opštinu i tip puta preko OpenStreetMap-a (potreban internet) |
| `AUTO_REPORT_ENABLED` | `true` \| `false` | automatska prijava ozbiljnih i potvrđenih oštećenja |

Model se trenira van servera (Google Colab ili računar sa grafičkom karticom), po uputstvu u `backend/ml/README.md`.

**Frontend** (http://localhost:5173)
```bash
cd frontend
npm install
npm run dev
```

**Demo podaci i test vožnja**
```bash
cd backend
$PY -m tools.seed --reset                          # demo oštećenja po Nišu
$PY -m tools.smoke ../sample_data/trips/<ime>      # obrada test vožnje + precision/recall
```
Video snimci test vožnji nisu u repozitorijumu; kopiraju se u `sample_data/trips/<ime>/` pre pokretanja.

**Čist start za demonstraciju** (pravi model i nazivi ulica; u `backend/.env`: `DETECTOR=yolo`, `GEOCODER=nominatim`, a model u `backend/weights/best.pt`)
```bash
cd backend
$PY -m uvicorn app.main:app --port 8000                # 1. terminal: server
$PY -m tools.seed --reset                              # 2. terminal: prazna baza + demo oštećenja po Nišu
$PY -m tools.smoke ../sample_data/trips/<snimak-1>     # prva vožnja: nova oštećenja
$PY -m tools.smoke ../sample_data/trips/<snimak-2>     # ista ulica još jednom: ista oštećenja dobijaju potvrdu druge vožnje
```
`seed --reset` radi i dok server radi. Posle toga je na mapi ~40 demo oštećenja i oštećenja iz dve vožnje, sa izmerenom tačnošću u odnosu na ručno popisane rupe.

## Snimanje telefonom

Kamera, GPS i akcelerometar u browser-u rade samo preko HTTPS-a, pa se koristi ngrok:
```bash
ngrok http 5173
```
Na telefonu otvoriti `https://<ngrok-link>/record`, pa „Dozvoli pristup“ → „Start“ → „Stop“ → „Otpremi“. Vožnja se šalje na server, obrađuje i otvara se njena stranica. Ako otpremanje ne uspe, „Sačuvaj na telefon“ čuva video i telemetriju.

Ako backend radi na drugom računaru, u `frontend/.env.local` upisati `BACKEND_URL=http://<ip-adresa>:8000`, a backend pokrenuti sa `--host 0.0.0.0`.

## Testovi

```bash
cd backend
$PY -m pytest -q          # testovi servera i AI logike
cd ../frontend
npm run build             # provera tipova i build veb aplikacije
```
