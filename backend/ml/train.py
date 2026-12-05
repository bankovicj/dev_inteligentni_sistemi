"""Fine-tune a pretrained (COCO) YOLO model on the prepared RDD2022 subset and evaluate it on the test split.

Runs the same on Google Colab, a local GPU machine or (slowly) on CPU:

    python ml/train.py --data ml/datasets/rdd2022-yolo/data.yaml --model yolo11n.pt --epochs 30 --name e1-baseline

Outputs go to ml/runs/<name>/ (weights/best.pt, training curves, confusion matrix) and
ml/runs/<name>/test_metrics.json (mAP50, mAP50-95, precision, recall overall and per class).

If training stops (e.g. a Colab session ends), run the same command with --resume: it continues
from ml/runs/<name>/weights/last.pt with the same settings, then evaluates as usual. This also works
on another machine: copy the run folder to <project>/<name>/ there and pass the local --data path;
the checkpoint's own paths (dataset, output folder) are replaced with the local ones.
"""

import argparse
import json
import shutil
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent


def test_metrics(model, data: str, imgsz: int, device: str, out_dir: Path) -> dict:
    """Evaluate on the held-out test split and return overall and per-class metrics."""
    r = model.val(data=data, split="test", imgsz=imgsz, device=device, plots=True,
                  project=str(out_dir.parent), name=f"{out_dir.name}-test", exist_ok=True)
    per_class = {}
    for i, cls in enumerate(r.box.ap_class_index):
        p, rec, ap50, ap = r.box.class_result(i)
        per_class[r.names[int(cls)]] = {"precision": p, "recall": rec, "map50": ap50, "map50_95": ap}
    return {
        "map50": r.box.map50,
        "map50_95": r.box.map,
        "precision": r.box.mp,
        "recall": r.box.mr,
        "per_class": per_class,
        "inference_ms_per_image": r.speed.get("inference"),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True, help="data.yaml written by prepare_rdd2022.py")
    p.add_argument("--model", default="yolo11n.pt", help="pretrained weights (COCO), e.g. yolo11n.pt, yolo26n.pt")
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--batch", type=int, help="default 16, -1 = auto by GPU memory; with --resume: from the checkpoint")
    p.add_argument("--device", default="", help="'' = GPU if available, else cpu; or 0, cpu")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--project", type=Path, default=ML_DIR / "runs", help="where runs are saved")
    p.add_argument("--name", default="train")
    p.add_argument("--patience", type=int, default=20, help="early stop after N epochs without val improvement")
    p.add_argument("--export-to", type=Path, help="copy best.pt here when done (e.g. weights/best.pt)")
    p.add_argument("--amp", action=argparse.BooleanOptionalAction, default=True,
                   help="mixed precision; --no-amp if training fails or loss is NaN (e.g. on some AMD GPUs)")
    p.add_argument("--resume", action="store_true", help="continue a stopped run <name> from its last.pt")
    args = p.parse_args()

    from ultralytics import YOLO

    project = args.project.resolve()
    run_dir = project / args.name
    if args.resume:
        last = run_dir / "weights" / "last.pt"
        if not last.is_file():
            raise SystemExit(f"Nema {last}: nema prekinutog treninga '{args.name}' za nastavak")
        model = YOLO(last)
        trained = model.ckpt["train_args"]  # settings (epochs, batch, ...) come from the checkpoint
        args.model, args.epochs, args.imgsz = trained["model"], trained["epochs"], trained["imgsz"]
        # paths and the device are local; with --batch given, it replaces the checkpoint's batch size
        local = dict(data=args.data, save_dir=str(run_dir), device=args.device, workers=args.workers)
        if args.batch is not None:
            local["batch"] = args.batch
        model.train(resume=True, **local)
    else:
        YOLO(args.model).train(
            data=args.data, epochs=args.epochs, imgsz=args.imgsz, batch=16 if args.batch is None else args.batch, device=args.device,
            workers=args.workers, patience=args.patience, project=str(project), name=args.name,
            exist_ok=True, seed=0, plots=True, amp=args.amp,
        )
    best = YOLO(run_dir / "weights" / "best.pt")
    metrics = test_metrics(best, args.data, args.imgsz, args.device, run_dir)
    metrics.update({"model": args.model, "epochs": args.epochs, "imgsz": args.imgsz})
    (run_dir / "test_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"\nTest split: mAP50 {metrics['map50']:.3f}  mAP50-95 {metrics['map50_95']:.3f}  "
          f"P {metrics['precision']:.3f}  R {metrics['recall']:.3f}")
    for cls, m in metrics["per_class"].items():
        print(f"  {cls}: P {m['precision']:.3f}  R {m['recall']:.3f}  mAP50 {m['map50']:.3f}")
    if args.export_to:
        args.export_to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(run_dir / "weights" / "best.pt", args.export_to)
        print(f"best.pt -> {args.export_to}")


if __name__ == "__main__":
    main()
