# AGENTS.md – instrukcije za rad na projektu RupAI

Ovaj fajl važi za svakog ko menja kod u ovom repozitorijumu: za članove tima i za AI asistente (Claude Code, Copilot, Cursor...). Pročitaj ga pre prve izmene.

## 1. Šta je projekat

**RupAI – Uočavanje Putnih oštećenja uz AI.** To je MVP za predmet *Inteligentni sistemi* (master studije, Elektronski fakultet u Nišu). Telefon u vozilu snima put tokom vožnje. AI model prepoznaje udarne rupe i pukotine na snimku, a GPS i akcelerometar potvrđuju nalaz i određuju njegovu lokaciju. Nalazi iz više vožnji se spajaju u jedinstvena oštećenja i boduju po ozbiljnosti. Prikazuju se na veb mapi sa listom prioriteta, a za najozbiljnija sistem automatski pravi prijavu nadležnima po šablonu (bez LLM-a).

Prateći dokumenti, koje **uvek** držiš ažurnim:

| Fajl | Namena | Kada se menja |
|---|---|---|
| [PLAN.md](PLAN.md) | Plan po fazama predmeta, zadaci za BE i FE, statusi (checkbox) | Kad završiš ili dodaš zadatak, ili se promeni rok |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Ugovor između BE i FE: API, modeli podataka, formati, konfiguracija | **U istom commitu** u kom menjaš API, model podataka ili format |
| [DESCRIPTION.md](DESCRIPTION.md) | Opis za ljude: šta je urađeno, zašto, koje alternative su odbačene, šta je isprobano, rezultati. Koristi se za odbranu i izveštaj | Posle svake bitne odluke, eksperimenta ili završene celine |
| [README.md](README.md) | README **finalnog** repoa: šta je projekat i kako se pokreće (samostalno, bez linkova ka razvojnim fajlovima) | Kad se promeni način pokretanja |
| `reports/faza-N.md` | Kratak izveštaj za profesora po fazi | **Samo kad tim to zatraži**, po pravilima iz [§10](#10-izveštaji-po-fazama-za-profesora) |

## 2. Struktura repozitorijuma

```
backend/      Python (FastAPI) – API, obrada vožnji, AI pipeline, prijave
  app/        izvorni kod servera
  ml/         treniranje i evaluacija modela (notebook, skripte, data.yaml)
  tools/      CLI alati: seed, smoke test, simulator telemetrije
  tests/      pytest
  weights/    istrenirani model (best.pt)
  data/       runtime: SQLite baza, upload-ovi, isečci kadrova (NE ide u git)
frontend/     React + Vite + TypeScript – veb aplikacija (mapa, vožnje, detalj oštećenja)
sample_data/  naše test vožnje: trips/<ime>/video.* (nije u git-u) + telemetry.json + ground_truth.json; rute za simulator
reports/      izveštaji za profesora po fazama: faza-2.md, faza-3.md, ... (vidi §10)
```

Detaljan raspored fajlova je u [ARCHITECTURE.md](ARCHITECTURE.md#3-struktura-koda).

## 3. Osnovni principi (MVP!)

Ovo je MVP za fakultetski projekat, ne produkcioni sistem. Svaka odluka treba da ispuni tri uslova: **radi, lako se testira i lako se objašnjava na odbrani.**

1. **Jednostavno pre optimizovanog.** Bez keša, redova poruka, mikroservisa i preuranjenih apstrakcija. Jedna funkcija koja radi jednu stvar je bolja od tri klase sa interfejsima. Ne dodaj sloj koji nam sada ne treba.
2. **Telefon preko browser-a, bez nativne aplikacije.** „Vožnja“ je par: video + telemetrija (`.json` sa GPS i akcelerometrom). Šalje se na BE uvek istim endpointom, bez obzira na to odakle dolazi:
   - snimljena telefonom na stranici `/record` (PWA, otvara se preko ngrok-a, [§4.5](#45-snimanje-telefonom-preko-ngrok-a)), gde se video i senzori snimaju zajedno i sinhronizovano;
   - **rezerva:** običan video + telemetrija generisana skriptom `backend/tools/simulate_trip.py` duž iste ulice.
   AI deo ne zavisi od toga odakle su podaci. Nema nativne aplikacije ni deploy-a na server.
3. **Sve mora da radi bez GPU-a i bez interneta.** Postoje *mock* režimi:
   - `DETECTOR=mock` – lažni detektor, deterministički (seed), bez modela;
   - `GEOCODER=none` – bez poziva Nominatim-u.
   Testovi i FE razvoj uvek rade u mock režimu. Pravi model i geokodiranje se uključuju preko `.env`.
4. **Ugovor prvo (contract-first).** Dve osobe razvijaju paralelno. FE i BE se dogovaraju **isključivo** preko [ARCHITECTURE.md](ARCHITECTURE.md). Promena endpointa, polja ili enum vrednosti ide ovim redom: prvo ARCHITECTURE.md, zatim kod. Svaka promena ugovora dobija red u sekciji *Changelog ugovora*.
5. **Malo zavisnosti.** Pre nove biblioteke proveri da li postojeće rešavaju problem. Svaku novu zavisnost dodaj u [DESCRIPTION.md](DESCRIPTION.md) sa jednom rečenicom „zašto“.
6. **Čiste funkcije za AI logiku.** Fuzija senzora, klasterovanje, bodovanje i pravilo za auto-prijavu su čiste funkcije (ulaz → izlaz, bez baze i mreže), da bi se lako testirale i objasnile. Pipeline ih samo poziva redom.
7. **Parametri na jednom mestu.** Pragovi (radijus klastera, prag udara, težine ozbiljnosti) žive u `backend/app/config.py`, ne kao „magični brojevi“ po kodu.

## 4. Pokretanje i validacija

> Komande važe kad kod postoji (od Sprinta 1). Svaki blok počinje iz korena repoa (zato `cd backend` / `cd frontend`).
> AI agenti: posle svake izmene koda prođi kroz [§4.4](#44-validacija-posle-izmene-obavezno) i u odgovoru napiši šta je prošlo, a šta nije.

### 4.0 Windows ili Linux/macOS: jedina razlika je putanja do Python-a u venv-u

| | Windows (Git Bash ili PowerShell) | Linux / macOS |
|---|---|---|
| Python za pravljenje venv-a | `python` | `python3` |
| Python iz venv-a (`$PY` u daljem tekstu) | `.venv/Scripts/python` | `.venv/bin/python` |
| Aktivacija (nije potrebna) | Git Bash: `source .venv/Scripts/activate` · PowerShell: `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| Kopiranje fajla | Git Bash: `cp` · PowerShell: `Copy-Item` | `cp` |

U bash-u (Git Bash, Linux, macOS) se može postaviti promenljiva, pa sve komande ispod rade doslovno:
```bash
PY=.venv/Scripts/python      # Windows (Git Bash)
PY=.venv/bin/python          # Linux / macOS
```
U PowerShell-u se `$PY` zamenjuje sa `.venv\Scripts\python`. Venv nije potrebno aktivirati, jer se uvek poziva njegov Python, a to je pogodno i za agente.

### 4.1 Preduslovi
- Python **3.11+** (`python --version` / `python3 --version`), Node.js **20+** (`node --version`), git.
- Linux (Debian/Ubuntu): `sudo apt install python3-venv` ako `python3 -m venv` javi grešku. OpenCV iz pip-a (`opencv-python-headless`) ne traži sistemske biblioteke.
  Bez `sudo`, ili kad je sistemski Python noviji od onog koji podržava PyTorch: `uv venv --python 3.12 --seed .venv` pravi isti `.venv` ([uv](https://docs.astral.sh/uv/) sam preuzme Python 3.12).
- Bez GPU-a: sve radi na CPU-u. Za pravi model treba `backend/weights/best.pt`, a bez njega se koristi `DETECTOR=mock`.
- Snimci vožnji se nalaze u `sample_data/trips/<ime>/` (video nije u git-u, vidi [§7](#7-ml-deo-i-test-snimci)).
- Za snimanje telefonom: nalog na ngrok-u i instaliran `ngrok` ([§4.5](#45-snimanje-telefonom-preko-ngrok-a)).

### 4.2 Backend (port 8000)
Prvi put:
```bash
cd backend
python -m venv .venv                 # Linux/macOS: python3 -m venv .venv
$PY -m pip install -r requirements.txt   # za DETECTOR=yolo: -r requirements-yolo.txt (+ Ultralytics i PyTorch za CPU)
cp .env.example .env                 # PowerShell: Copy-Item .env.example .env
```
Pokretanje:
```bash
cd backend
$PY -m uvicorn app.main:app --reload --port 8000
# Swagger: http://localhost:8000/docs   ·   health: http://localhost:8000/api/health
```
- Režim rada se bira u `backend/.env`: `DETECTOR=mock|yolo`, `GEOCODER=none|nominatim` (sve promenljive su u ARCHITECTURE.md §9).
- Čist početak: `$PY -m tools.seed --reset` prazni bazu, briše otpremljene snimke i isečke kadrova, pa puni bazu demo oštećenjima (radi i dok server radi). Bez `--reset` samo dodaje. Ako `backend/data/` obrišeš ručno, baza se pravi ponovo pri startu.

### 4.3 Frontend (port 5173)
Isto na svim sistemima:
```bash
cd frontend
npm install                     # prvi put i kad se promeni package.json
npm run dev                     # http://localhost:5173 (Vite proxy: /api i /media → :8000)
```
BE mora da radi da bi FE imao podatke.

### 4.4 Validacija posle izmene (obavezno)

| # | Šta | Komanda | Očekivano |
|---|---|---|---|
| 1 | BE testovi | `cd backend && $PY -m pytest -q` | svi prolaze |
| 2 | BE se podiže | pokreni uvicorn u pozadini, pa `curl -s http://localhost:8000/api/health` | `{"status": "ok", ...}` |
| 3 | Podaci za FE | `$PY -m tools.seed --reset` pa `curl -s "http://localhost:8000/api/damages?limit=3"` | JSON lista sa 3 oštećenja |
| 4 | Ceo tok nad stvarnom vožnjom | `$PY -m tools.smoke ../sample_data/trips/<ime>` | otpremi video i telemetriju, sačeka obradu, ispiše statistiku vožnje, broj oštećenja i auto-prijava; ako postoji `ground_truth.json`, ispiše i precision/recall |
| 5 | FE se builduje | `cd frontend && npm run build` | bez TS grešaka |
| 6 | FE ručno (kad se menja UI) | `npm run dev`, otvori stranicu koja je menjana | nema grešaka u konzoli pregledača, podaci se vide |
| 7 | Snimanje (kad se menja `/record`) | ngrok po §4.5, kratko snimanje telefonom (10–20 s, može i u hodu) | vožnja se pojavi u `/trips`, obrada završi sa `done`, telemetrija ima GPS i akcelerometar |

- Koraci 1–4 se izvršavaju iz `backend/`, a 5–6 iz `frontend/`. Korak 7 radi samo čovek sa telefonom; agent ga ne može izvršiti, nego ga navodi kao „potrebna ručna provera“.
- Kada šta: izmena samo FE → koraci 5 i 6 (i 7 za `/record`). Izmena BE logike → 1 i 4. Izmena API-ja → svi koraci.
- Korak 4 radi i sa `DETECTOR=mock` (brzo, proverava tok) i sa `DETECTOR=yolo` (sporije, proverava model). U izveštaju o validaciji navedi koji je režim korišćen.
- Procese koje je agent pokrenuo u pozadini (uvicorn, vite, ngrok) treba ugasiti na kraju. Ako je port zauzet, prvo proveri da li server već radi (`curl .../api/health`) pre nego što pokreneš novi.

### 4.5 Snimanje telefonom preko ngrok-a

Kamera, GPS i akcelerometar u browser-u rade samo preko **HTTPS-a**. ngrok daje javni HTTPS link ka našem računaru, pa telefon otvara aplikaciju bez ikakvog deploy-a.

Jednom:
1. Napravi besplatan nalog na ngrok.com i instaliraj `ngrok` (Windows: `winget install ngrok.ngrok` ili zip sa sajta; Linux: paket ili tarball sa sajta; macOS: `brew install ngrok`).
2. `ngrok config add-authtoken <token-sa-dashboard-a>`
3. (preporuka) U ngrok dashboard-u uzmi besplatan statički domen, da link bude isti svaki put.

Svaki put:
```bash
# terminal 1: backend (§4.2)   ·   terminal 2: frontend (§4.3)
ngrok http 5173                              # ili: ngrok http --url=<tvoj-staticki-domen> 5173
```
- Na telefonu otvori `https://<...>.ngrok-free.app/record` (ili svoj domen). Pri prvom otvaranju ngrok prikaže stranicu upozorenja; klikni „Visit Site“.
- Telefon i računar **ne moraju** biti na istoj mreži. Snimak ide preko ngrok-a na naš BE, kroz isti Vite proxy kao i obično.
- Vite mora da prihvati ngrok domen: u `vite.config.ts` stoji `server.allowedHosts: ['.ngrok-free.app', '.ngrok-free.dev', '.trycloudflare.com']`.
- Dok ngrok radi, **svako ko ima link** može da otvori aplikaciju. Gasi ga posle snimanja.
- Rezerva bez naloga: `cloudflared tunnel --url http://localhost:5173` (Cloudflare quick tunnel) daje sličan HTTPS link.
- Snimljena vožnja se iz baze prebacuje u test skup sa `$PY -m tools.export_trip <trip_id> ../sample_data/trips/<ime>` (kopira video i telemetriju).

### 4.6 Dva laptopa: BE na jednom, FE (i `/record`) na drugom

Radi bez izmena u kodu. Telefon priča **samo sa FE laptopom** (preko ngrok-a), a Vite proxy na FE laptopu prosleđuje `/api` i `/media` do BE laptopa. Browser zato vidi jednu adresu, pa CORS nije potreban. Adresa BE-a se podešava u `frontend/.env.local` promenljivom `BACKEND_URL` (podrazumevano `http://localhost:8000`).

```
telefon ──HTTPS (ngrok, FE laptop)──► Vite :5173 ──proxy /api, /media──► uvicorn :8000 (BE laptop)
```

**Varijanta A: oba laptopa na istoj mreži (preporuka).** Treba **samo jedan** ngrok tunel.
1. BE laptop: pokreni BE da sluša na mreži, ne samo lokalno:
   ```bash
   $PY -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   Saznaj IP adresu (Windows: `ipconfig`, Linux: `ip addr` ili `hostname -I`), npr. `192.168.1.20`.
   Windows: na pitanje firewall-a dozvoli Python na **privatnoj** mreži. Ako pitanja nije bilo: `netsh advfirewall firewall add rule name="RupAI BE" dir=in action=allow protocol=TCP localport=8000` (PowerShell kao administrator). Linux sa `ufw`: `sudo ufw allow 8000/tcp`.
2. FE laptop: `frontend/.env.local` → `BACKEND_URL=http://192.168.1.20:8000`, pa `npm run dev`.
   Provera sa FE laptopa: `curl http://192.168.1.20:8000/api/health`.
3. FE laptop: `ngrok http 5173` → na telefonu `https://<link>/record`.

Napomena: javne i fakultetske Wi-Fi mreže često blokiraju saobraćaj između uređaja. Tada koristi hotspot sa telefona za oba laptopa ili varijantu B.

**Varijanta B: laptopovi na različitim mrežama.** Trebaju **dva** tunela, a besplatan ngrok dozvoljava samo jednog pokrenutog agenta po nalogu. Zato **svaki laptop koristi nalog svog člana tima**.
1. BE laptop: BE normalno (§4.2), pa `ngrok http 8000` → npr. `https://be-xyz.ngrok-free.app`.
2. FE laptop: `frontend/.env.local` → `BACKEND_URL=https://be-xyz.ngrok-free.app`, pa `npm run dev` i `ngrok http 5173`.
3. Vite proxy šalje header `ngrok-skip-browser-warning: 1`, da BE tunel ne vrati stranicu upozorenja umesto JSON-a.

**Besplatan ngrok, na šta paziti**
- Bez statičkog domena link se menja pri svakom pokretanju, pa se u varijanti B menja i `BACKEND_URL`. Zato svako uzme svoj besplatni statički domen.
- Besplatni plan ima mesečno ograničenje prenosa podataka (proveri trenutni iznos na ngrok sajtu). Snimak je ~20 MB po minutu. U varijanti B video prolazi kroz oba tunela, pa se broji dvaput. Snimati kraće vožnje (1–3 min).
- Obrada (YOLO) se radi na BE laptopu, pa za BE treba izabrati jači laptop.

## 5. Backend (Python)

- **Python 3.11+**, **FastAPI**, **SQLModel** nad **SQLite**, **Ultralytics YOLO**, **OpenCV**. Bez LLM-a: prijave se prave šablonom (ARCHITECTURE.md §8.6).
- Pokretanje i testovi: [§4](#4-pokretanje-i-validacija). Testovi se pokreću pre svakog commita koji dira `app/`.
- Konvencije:
  - JSON polja i Python identifikatori su `snake_case`. Kod i komentari su na engleskom, a poruke koje vidi korisnik na srpskom.
  - Routeri (`app/routers/`) samo validiraju ulaz i pozivaju servise. Logika ide u `app/services/`.
  - Duga obrada (video) ide kroz FastAPI `BackgroundTasks`. Ne uvodimo Celery ni Redis.
  - Greške se vraćaju kao `HTTPException` sa porukom na srpskom (format je u ARCHITECTURE.md).
  - Ne optimizuj inference (batch, ONNX, TensorRT) dok obrada demo vožnje (~2 min snimka) traje kraće od ~2 min na CPU-u.

## 6. Frontend (React)

- **React 18 + Vite + TypeScript**, **react-router**, **Leaflet / react-leaflet** sa OpenStreetMap pločicama (bez API ključa).
- Bez UI biblioteke i bez globalnog state menadžera. Koristimo običan CSS i `useState`/`useEffect`, plus jedan mali `useFetch` hook.
- Pokretanje: [§4.3](#43-frontend-port-5173).
- Stranica `/record` (snimanje telefonom) koristi `getUserMedia`, `MediaRecorder`, `Geolocation` i `DeviceMotionEvent`, a oni rade samo preko HTTPS-a (ngrok) ili na `localhost`-u. Mora se probati na **pravom telefonu**, i na Android Chrome-u i na iOS Safari-ju ako ih imamo. Detalji su u ARCHITECTURE.md §10.1.
- Sve API pozive radi **samo** `src/api/client.ts`. Tipovi u `src/api/types.ts` su 1:1 preslikani iz ARCHITECTURE.md. Kad se ugovor promeni, menjaju se i tipovi.
- Tekst u UI-ju je na srpskom (latinica).
- FE se može razvijati bez gotovog BE pipeline-a: BE u mock režimu + `python -m tools.seed` daje dovoljno podataka za mapu i listu.

## 7. ML deo i test snimci

- Skup podataka: **RDD2022** (klase D00, D10, D20, D40). Trenira se podskup, opisano u PLAN.md i DESCRIPTION.md.
- Treniranje se radi van servera (Google Colab / Kaggle GPU) po [backend/ml/](backend/ml/). U repo ide samo `backend/weights/best.pt` (≈6 MB za „nano“ model) i rezultati evaluacije (mAP, matrica konfuzije) kao slike/tabela u DESCRIPTION.md.
- **Trening i dotreniranje** se rade na RDD2022 (i po potrebi na drugim javnim skupovima).
- **Testiramo na našim snimcima** (Niš ili bilo gde drugde): 2 videa ulice sa nekoliko jasno vidljivih rupa, poželjno snimljena preko `/record`.
- Jedino pravilo: kadrovi iz test snimaka **ne smeju** ući u trening. Inače model „vidi“ test unapred, pa rezultat na testu nije realan.
- Svaka test vožnja je folder `sample_data/trips/<ime>/` sa:
  - `video.mp4`: **ne ide u git** (prevelik). Deli se preko zajedničkog Drive-a i ručno kopira u folder;
  - `telemetry.json` (format u ARCHITECTURE.md §5): ide u git;
  - `ground_truth.json`: ručno popisane rupe u videu (format u ARCHITECTURE.md §5.1). Ide u git i služi za merenje tačnosti.
- **Skupovi podataka, video snimci i baza ne idu u git.** Koriste se `.gitignore` i linkovi za preuzimanje u README/DESCRIPTION.

## 8. Git i saradnja dve osobe

- Grane: `be/<kratak-opis>`, `fe/<kratak-opis>`, `ml/<kratak-opis>`, `docs/<kratak-opis>`. U `main` se ulazi kroz PR (ili direktno, kad je promena mala i dogovorena).
- Commit poruke su kratke, na engleskom, u imperativu (`Add trip upload endpoint`).
- Konflikt u ARCHITECTURE.md se rešava razgovorom, ne „ko poslednji push-uje“.
- Nikad ne commit-uj `.env`, API ključeve ni lične podatke.

### 8.1 Ovo je razvojni repo; finalni repo je poseban

Kad sve bude gotovo, pravi se **novi repozitorijum** koji sadrži samo implementaciju, sa čistim commit-ovima po fazama. Razvojni fajlovi **ne idu** u njega: AGENTS.md, CLAUDE.md, PLAN.md, ARCHITECTURE.md, DESCRIPTION.md, `reports/`, `.claude/`. Spisak je u `.gitattributes` (`export-ignore`).

Pravila koja iz toga slede, za ljude i agente:
1. **Kod ne sme zavisiti od razvojnih fajlova.** U kodu, komentarima, testovima i porukama nema referenci tipa „vidi ARCHITECTURE.md §8“. Komentar u `config.py` sam objašnjava parametar.
2. **README.md je README finalnog repoa.** Mora sam da bude dovoljan: opis, pokretanje (Windows i Linux), snimanje telefonom, testovi. Ne linkuje razvojne fajlove.
3. Sve što pripada implementaciji (`backend/`, `frontend/`, `sample_data/`, `.gitignore`, `README.md`) živi u svojim folderima i ne meša se sa razvojnim fajlovima u korenu.
4. **Tag na kraju svakog sprinta i faze** u ovom repou, kad je sve iz PLAN.md za taj deo `[x]` i validacija (§4.4) prolazi: `sprint-1` … `sprint-6`, `faza-2`, `faza-3`, …, `v1.0`. Tagove pravi čovek (ili agent na izričit zahtev).

Pravljenje finalnog repoa (na kraju projekta): za svaki tag redom se snimak stanja prenese u novi repo kao jedan commit:
```bash
# jednom: prazan finalni repo pored ovog
git init ../rupai && cd ../rupai
# za svaki tag redom (sprint-1, sprint-2, ...):
git rm -rq --ignore-unmatch . && git -C ../dev_inteligentni_sistemi archive <tag> | tar -x
git add -A && git commit -m "<Faza/Sprint N: kratak opis>"
```
`git archive` sam izostavlja fajlove iz `.gitattributes`. Poruke commit-ova u finalnom repou se pišu ručno, po fazama; ovde u razvojnom repou commit-ovi mogu biti sitni i „neuredni“.

## 9. Checklist pre završetka zadatka (obavezno, i za AI agente)

- [ ] Prošla je validacija iz [§4.4](#44-validacija-posle-izmene-obavezno) (bar koraci koji se odnose na izmenu).
- [ ] Ako si menjao API, model podataka, format telemetrije ili env promenljive → **ARCHITECTURE.md** je ažuriran, uključujući *Changelog ugovora*.
- [ ] **PLAN.md**: označen završen zadatak `[x]`, dodati novi zadaci ako su se pojavili.
- [ ] **DESCRIPTION.md**: zapisana bitna odluka ili eksperiment (šta, zašto, alternative, rezultat), jezikom razumljivim za odbranu.
- [ ] **README.md**: ažuriran ako se promenio način pokretanja.
- [ ] Nisu dodate nepotrebne zavisnosti, a nema ni zakomentarisanog mrtvog koda.

## 10. Izveštaji po fazama (za profesora)

Kad su FE i BE deo faze gotovi, jedan od nas traži od agenta izveštaj („izgeneriši izveštaj za fazu N“). Agent tada radi **samo** ovo, po pravilima ispod.

### 10.1 Šta profesor traži po fazi (iz zadatka predmeta)

| Faza | Traženi izlaz | Sadržaj izveštaja | Glavni izvor |
|---|---|---|---|
| 1. Inicijalna | Spisak članova, naslov, akronim, kratak opis | Već predato 16.11.2026; ne generiše se ponovo | – |
| 2. Definisanje problema | Izveštaj sa definicijom funkcionalnosti | Problem (kratko) · ciljne grupe korisnika · osnovne funkcionalnosti · AI funkcionalnosti (šta i zašto AI) · van opsega MVP-a | DESCRIPTION.md §1–3 |
| 3. Tehnologije i podaci | **Korigovani** izveštaj faze 2 + tehnologije + skupovi podataka | Sve iz faze 2 (ispravljeno prema primedbama i trenutnom stanju) · tehnologije i alati · AI biblioteke (izbor i alternative) · skupovi podataka (analiza, izbor, podskup) | `reports/faza-2.md`, DESCRIPTION.md §5–7 |
| 4. MVP | Prezentacija MVP-a, korekcije, konačna verzija | Šta je implementirano (po AI komponentama) · arhitektura u jednoj slici · rezultati (mAP, precision/recall na našim snimcima) · primedbe sa prezentacije i šta je ispravljeno · ograničenja | DESCRIPTION.md §4, §7–8, §10–11 |
| 5. Testiranje kod korisnika | Prezentacija potencijalnim korisnicima | Ko je testirao · scenario · rezultati (uspešnost zadataka, SUS) · glavni komentari · zaključak i dalji koraci | DESCRIPTION.md §9, §11 |

### 10.2 Pravila

1. **Pre pisanja proveri PLAN.md.** Ako zadaci te faze (FE i BE) nisu označeni `[x]`, navedi šta fali i pitaj da li se izveštaj ipak pravi.
2. **Kratko:** cilj je **2–4 strane** (oko 800–1500 reči), i nikako preko 5. Tabele i liste umesto dugih pasusa. Najviše jedan dijagram i do 3 slike.
3. **Za profesora, ne za programere:** bez koda, endpointa, imena fajlova i env promenljivih. Tehnički detalji ostaju u ARCHITECTURE.md.
4. **Ništa se ne izmišlja.** Brojevi (mAP, precision, SUS...) se uzimaju samo iz DESCRIPTION.md. Ako tamo stoji `TBD` ili prazno polje, agent pita, a ne procenjuje.
5. **Jezik:** srpski, latinica, sa dijakritikom; ton stručan i jednostavan.
6. **Zaglavlje** (isto kao u fazi 1):
   ```
   RupAI – Uočavanje Putnih oštećenja uz AI
   Inteligentni sistemi 2026/27, Elektronski fakultet u Nišu · Faza N: <naziv faze> · <datum>
   Tim: Nikola Begović (2396), Jovan Banković (2377)
   ```
7. **Fajl:** `reports/faza-N.md` (markdown). PDF se pravi samo na zahtev, iz istog fajla. Prethodna verzija se ne briše, nego se prepisuje (istorija je u git-u).
8. **Posle generisanja:** u PLAN.md označiti izlaz faze u tabeli rokova (status) i dodati red u dnevnik rada u DESCRIPTION.md. U odgovoru dati link ka fajlu i spisak mesta koja tim treba da proveri ili dopuni.

## 11. Napomene za AI asistente

- Pre kodiranja pročitaj ARCHITECTURE.md (ugovor) i PLAN.md (trenutna faza i zadaci).
- Posle kodiranja sam pokreni projekat i validaciju po §4.4. Ne prijavljuj zadatak kao gotov ako testovi ili build ne prolaze. Ako nešto ne možeš da pokreneš (npr. nema videa u `sample_data/`), napiši to eksplicitno.
- Drži se dela posla koji ti je zadat (BE ili FE). Ako zadatak zahteva promenu ugovora, prvo je predloži i upiši u ARCHITECTURE.md, pa tek onda menjaj kod.
- Ne uvodi nove arhitekturne elemente (baze, redove, framework-e, state menadžere) bez eksplicitnog zahteva.
- U DESCRIPTION.md piši za čoveka koji brani projekat pred profesorom: kratko, konkretno, sa razlozima i brojevima, bez marketinga.
