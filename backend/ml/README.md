# ml/ – trening i evaluacija detektora oštećenja

Detektor je Ultralytics YOLO (nano), dotreniran sa COCO težina na podskupu skupa **RDD2022** sa 4 klase:

| id | RDD2022 | Klasa u aplikaciji |
|---|---|---|
| 0 | D00 | `longitudinal_crack` (uzdužna pukotina) |
| 1 | D10 | `transverse_crack` (poprečna pukotina) |
| 2 | D20 | `alligator_crack` (mrežasta pukotina) |
| 3 | D40 | `pothole` (udarna rupa) |

Ostale oznake iz RDD2022 (D01, D11, D43, D44, D50, Repair, Block crack) se ne koriste. Slika koja ima samo njih tretira se kao slika bez oštećenja.

| Fajl | Namena |
|---|---|
| `prepare_rdd2022.py` | `stats`: broj slika i instanci po zemlji i klasi (tabela + grafik) · `build`: XML → YOLO, izbor podskupa, podela train/val/test |
| `train.py` | dotreniranje + evaluacija na test podeli → `runs/<ime>/` i `runs/<ime>/test_metrics.json` |
| `train.ipynb` | isto to na Google Colab-u (GPU): preuzimanje skupa, priprema, trening, rezultati na Google Drive |
| `rdd2022_stats.png`, `rdd2022_stats.json` | statistika celog RDD2022 (train delovi) |
| `requirements.txt` | zavisnosti samo za trening (Ultralytics povlači PyTorch) |

Skup podataka i rezultati treninga (`datasets/`, `runs/`) nisu u git-u. U git ide samo konačni model `backend/weights/best.pt`.

## 1. Preuzimanje RDD2022

RDD2022 (*Road Damage Dataset 2022*, CRDDC'2022) je na figshare-u: <https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547>. Jedan zip od 13,3 GB sa po jednim zip-om za svaku zemlju.

```bash
cd backend
mkdir -p ml/datasets && cd ml/datasets
curl -L -C - -o RDD2022.zip https://ndownloader.figshare.com/files/38030910
unzip -q RDD2022.zip && cd RDD2022 && for z in *.zip; do unzip -q "$z" && rm "$z"; done
```

Licenca: slike su pod **CC BY-SA 4.0** (navedeno na <https://github.com/sekilab/RoadDamageDetector>). Citat:
D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, Y. Sekimoto, *RDD2022: A multi-national image dataset for automatic road damage detection*, Geoscience Data Journal 11(4), 846–862, 2024.

Anotacije postoje samo u `<Zemlja>/train/` (zvanične test slike nemaju oznake), pa se naši val i test skupovi prave iz train delova.

## 2. Statistika i priprema skupa

```bash
cd backend
$PY ml/prepare_rdd2022.py stats --root ml/datasets/RDD2022 --json ml/rdd2022_stats.json --chart ml/rdd2022_stats.png
$PY ml/prepare_rdd2022.py build --root ml/datasets/RDD2022 --out ml/datasets/rdd2022-yolo
```

Podrazumevani podskup (`build`):
- **zemlje:** Češka i Norveška (evropski putevi, najsličniji našim), Japan (najveći i najujednačeniji deo) i Indija (najviše udarnih rupa, D40);
- sve slike sa bar jednim oštećenjem + **10 % slika bez oštećenja** (pozadina, smanjuje lažne detekcije);
- slike veće od 1280 px se smanjuju (norveške su ~4000×2000), oznake su normalizovane pa se ne menjaju;
- **podela 80/10/10 po blokovima od 50 uzastopnih slika**: susedne slike su iz iste vožnje i skoro iste, pa bi nasumična podela stavila gotovo isti kadar i u train i u test i rezultat bi bio previše dobar;
- `--seed 42`, pa ista komanda uvek daje istu podelu.

Opcije: `--countries`, `--max-images` (najviše slika sa oštećenjem po zemlji, za brži trening), `--background-frac`, `--split`, `--block-size`, `--max-side`.

## 3. Trening

Trening na CPU-u nije praktičan (jedna epoha punog skupa traje oko pola sata). Postoje tri mogućnosti:

**A. Google Colab (besplatan GPU).** Otvoriti `train.ipynb` u Colab-u (*File → Upload notebook* ili *Open from GitHub*), izabrati GPU runtime i pokrenuti ćelije redom. Repozitorijum je privatan, pa notebook kod preuzima GitHub tokenom iz Colab *Secrets* (ključ `GH_TOKEN`, token koji sme samo da čita repo, sa kratkim rokom važenja). Notebook sam preuzima RDD2022, priprema skup i čuva rezultate na Google Drive (`MyDrive/rupai/runs/<ime>`). Na Colab GPU-u jedna epoha traje ~3,8 min (30 epoha ≈ 1 h 53 min), pa 100 epoha traje ~6 h. Ako se sesija prekine, u prvoj ćeliji postaviti `RESUME = True` i ponovo pokrenuti sve ćelije: trening se nastavlja od poslednje sačuvane epohe (`last.pt` na Drive-u).

**B. Računar sa NVIDIA grafičkom karticom.** Ista komanda kao na Colab-u:
```bash
cd backend
$PY -m pip install -r ml/requirements.txt          # PyTorch sa CUDA podrškom, po uputstvu sa pytorch.org
$PY ml/train.py --data ml/datasets/rdd2022-yolo/data.yaml --model yolo11n.pt --epochs 100 --batch -1 --name e2-final --export-to weights/best.pt
```

**C. AMD grafička kartica na Linux-u (ROCm), npr. Radeon RX 6800 XT.** PyTorch za AMD koristi ROCm; Ultralytics karticu vidi kao `device=0`, pa je komanda za trening ista. Na Windows-u PyTorch ne podržava starije AMD kartice (RX 6000), pa tamo ova opcija ne radi.

1. Drajver i ROCm (Ubuntu 22.04/24.04): instalirati `amdgpu-install` paket za svoju verziju Ubuntu-a sa <https://repo.radeon.com/amdgpu-install/> (uputstvo: <https://rocm.docs.amd.com>), pa:
   ```bash
   sudo amdgpu-install --usecase=rocm
   sudo usermod -aG render,video $USER       # pa se odjaviti i ponovo prijaviti
   rocminfo | grep gfx                       # RX 6800 XT: gfx1030
   ```
2. PyTorch za ROCm, pre ostalih paketa (verziju `rocmX.Y` uzeti sa <https://pytorch.org/get-started/locally/>, npr. `rocm7.14`):
   ```bash
   cd backend
   $PY -m pip install torch torchvision --index-url https://download.pytorch.org/whl/rocm7.14
   $PY -m pip install -r ml/requirements.txt
   $PY -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"   # True, AMD Radeon RX 6800 XT
   ```
3. Preuzimanje i priprema skupa po koracima 1 i 2, pa trening kao u B (`--device 0`). Ako trening pukne ili gubitak (`loss`) postane `nan`, ponoviti sa `--no-amp` (isključuje mešovitu preciznost).

**Prekinut trening** (bilo koja opcija): ista komanda sa `--resume` nastavlja trening `--name` od poslednje epohe (`runs/<ime>/weights/last.pt`), sa istim podešavanjima, pa radi evaluaciju na test podeli kao i obično.

**Nastavak na drugom računaru** (npr. Colab je prekinuo, a GPU više nije dostupan). Checkpoint pamti putanje sa Colab-a (`/content/...`), a `--resume` ih zamenjuje lokalnim: skupom iz `--data` i folderom `--project/--name`.
1. Sa Drive-a preuzeti ceo folder `MyDrive/rupai/runs/<ime>` (bar `weights/last.pt` i `results.csv`) i staviti ga u `backend/ml/runs/<ime>/`.
2. Lokalno napraviti isti skup (korak 2, iste zemlje i podrazumevani `--seed`, pa je i podela ista).
3. Nastaviti:
   ```bash
   $PY ml/train.py --resume --name <ime> --data ml/datasets/rdd2022-yolo/data.yaml --device 0 --export-to weights/best.pt
   ```
   Epohe, veličina slike i ostala podešavanja se uzimaju iz checkpoint-a. Veličina batch-a takođe, osim ako se zada `--batch` (npr. `--batch 16` kad grafička ima manje memorije nego Colab-ova). Mešovita preciznost (`--amp`) se pri nastavku ne može menjati: ako na AMD kartici trening pukne ili gubitak postane `nan`, pokreće se nov trening sa `--no-amp`.

Brza provera da ceo tok radi (i na CPU-u, ~15 s):
```bash
$PY ml/prepare_rdd2022.py build --root ml/datasets/RDD2022 --out ml/datasets/rdd2022-mini --max-images 40
$PY ml/train.py --data ml/datasets/rdd2022-mini/data.yaml --epochs 2 --imgsz 320 --device cpu --name sanity
```

## 4. Rezultati

Posle treninga `runs/<ime>/` sadrži `weights/best.pt`, krive učenja (`results.png`), a `runs/<ime>-test/` matricu konfuzije na test podeli. `test_metrics.json` ima mAP50, mAP50-95, precision i recall, ukupno i po klasi, i vreme inferencije po slici.

Konačni model se kopira u `backend/weights/best.pt` (`--export-to weights/best.pt`) i server ga koristi uz `DETECTOR=yolo`.

`results/<ime>/` čuva rezultate eksperimenata u repou (bez težina i skupa): `test_metrics.json`, `results.csv` i `results.png` (krive učenja), matricu konfuzije i F1 krivu na test podeli, i `threshold_sweep.json` (precision i recall po klasi za pragove pouzdanosti 0,25 / 0,35 / 0,5, poklapanje okvira IoU ≥ 0,5). `weights/best.pt` je trenutno bazni model E1.
