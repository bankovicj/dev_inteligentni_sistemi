# sample_data – test vožnje i rute

```
routes/<ulica>.json        ruta kao lista tačaka [lat, lon] redom vožnje (ulaz za simulator telemetrije)
trips/<ime>/
  video.mp4 | video.webm   snimak vožnje (NIJE u git-u, kopira se ručno)
  telemetry.json           GPS (~1 Hz) i akcelerometar (~50 Hz), vreme t u sekundama od početka videa
  ground_truth.json        ručno popisana oštećenja u videu (interval t_from–t_to i klasa), za precision/recall
```

## Rute

| Fajl | Opis | Izvor |
|---|---|---|
| `routes/bulevar-nemanjica.json` | Bulevar Nemanjića, Niš, od zapadnog kraja ka istoku, 1,94 km (85 tačaka) | Putanja za vožnju iz OSRM rutera nad OpenStreetMap podacima (© OpenStreetMap contributors, ODbL) |

## Vožnje

### `dev1` – razvojna vožnja (simulirana telemetrija)

Služi za razvoj i proveru toka obrade dok nemamo sopstvene snimke. **Nije test tačnosti modela.**

- **Video:** „Driving through Kapetani 170309“, autor Quahadi, Wikimedia Commons, licenca [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0), <https://commons.wikimedia.org/wiki/File:Driving_through_Kapetani_170309.webm>. Vožnja obalnim putem u Hrvatskoj, 55,6 s. Original je 4K webm; mi koristimo kopiju smanjenu na 1280×720 (mp4, bez zvuka). Na snimku nema izraženih rupa.
- **Telemetrija:** simulirana duž prvih 500 m Bulevara Nemanjića, 9 m/s (≈ 32 km/h), sa udarima u 9,0 s, 21,5 s, 34,0 s i 47,5 s. Lokacije, dakle, ne odgovaraju mestu snimanja.
- **Ground truth:** četiri „rupe“ neposredno pre simuliranih udara (jer kamera vidi oštećenje pre nego što ga točak pređe). To su izmišljene stavke, korisne samo za proveru toka u mock režimu detektora.

Priprema videa (jednom):
```bash
# preuzmi original sa linka iznad, pa:
ffmpeg -i Driving_through_Kapetani_170309.webm -vf scale=1280:720 -an sample_data/trips/dev1/video.mp4
```

Ponovno generisanje telemetrije (iz `backend/`):
```bash
$PY -m tools.simulate_trip --route ../sample_data/routes/bulevar-nemanjica.json \
    --duration 55.5 --speed 9 --hits 9.0,21.5,34.0,47.5 \
    --started-at 2026-12-05T10:00:00Z --seed 1 --out ../sample_data/trips/dev1/telemetry.json
```

## Simulator telemetrije

Za običan video bez senzora: `tools/simulate_trip.py` pravi `telemetry.json` duž rute, ravnomernom brzinom, sa malim šumom GPS-a (σ ≈ 2 m) i akcelerometra (σ ≈ 0,25 m/s²) i sa udarima u zadatim sekundama (`--hits`, očitane gledanjem videa). Bez `--speed` prelazi celu rutu za trajanje videa, a sa `--speed` samo njen početni deo. Isti `--seed` daje isti fajl.
