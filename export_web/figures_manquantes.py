"""Génère les figures manquantes du rapport (grille d'exemples, batch augmenté, courbes resnet18).

Les courbes sont reconstruites depuis les journaux d'epochs imprimés par fit() dans notebooks/training.ipynb
(cellules phase 1 et fine-tuning) : ce sont les runs dont sont issus resNet18_8ep_phase1.pt et resNet18_finetune.pt.
Usage : .venv/Scripts/python.exe export_web/figures_manquantes.py
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from src.donnees import get_loaders  # noqa: E402
from src.figures import grille_exemples, batch_augmente, courbes_entrainement, historique_depuis_log  # noqa: E402

FIGURES = RACINE / "reports" / "figures"
PROCESSED = RACINE / "data" / "processed"
MEAN, STD = 0.1943, 0.1810

print(grille_exemples(PROCESSED / "train.csv", FIGURES / "exemples_classes.png"))
print(grille_exemples(PROCESSED / "train.csv", FIGURES / "exemples_classes_en.png", langue="en"))

random.seed(0); np.random.seed(0); torch.manual_seed(0)
train_loader, _, _ = get_loaders(PROCESSED, MEAN, STD, mode="gris", num_workers=0, seed=0)
print(batch_augmente(train_loader, MEAN, STD, FIGURES / "batch_augmente.png"))
random.seed(0); np.random.seed(0); torch.manual_seed(0)
train_loader, _, _ = get_loaders(PROCESSED, MEAN, STD, mode="gris", num_workers=0, seed=0)
print(batch_augmente(train_loader, MEAN, STD, FIGURES / "batch_augmente_en.png", langue="en"))


def log_cellule(nb, debut_source):
    for c in nb["cells"]:
        if c["cell_type"] == "code" and "".join(c["source"]).lstrip().startswith(debut_source):
            return "".join("".join(o.get("text", "")) for o in c.get("outputs", []) if o.get("output_type") == "stream")
    raise ValueError(f"cellule introuvable : {debut_source!r}")


nb = json.loads((RACINE / "notebooks" / "training.ipynb").read_text(encoding="utf-8"))
phase1 = historique_depuis_log(log_cellule(nb, "optimizer = torch.optim.AdamW(model_resnet.fc.parameters()"))
phase2 = historique_depuis_log(log_cellule(nb, "# entrainement :"))
assert len(phase1["val_f1"]) == 8 and phase1["best_epoch"] == 8, phase1
assert len(phase2["val_f1"]) == 22 and phase2["best_epoch"] == 14, phase2
print(courbes_entrainement(
    [dict(nom="phase 1 (tête seule)", **phase1), dict(nom="phase 2 (fine-tuning)", **phase2)],
    FIGURES / "courbes_resnet18.png",
    titre="resnet18 : phase 1 puis fine-tuning (validation : 656 images)"))
print(courbes_entrainement(
    [dict(nom="phase 1 (head only)", **phase1), dict(nom="phase 2 (fine-tuning)", **phase2)],
    FIGURES / "courbes_resnet18_en.png",
    titre="resnet18: phase 1 then fine-tuning (validation: 656 images)", langue="en"))
