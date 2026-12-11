"""
src/figures.py : figures du rapport, enregistrées dans reports/figures/.

    from src.figures import grille_exemples, batch_augmente, courbes_entrainement
"""
import random
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

from src.donnees import absolu

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]


def _sauver(fig, chemin):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(chemin, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return chemin


def grille_exemples(manifeste, chemin, n_par_classe=6, seed=0, langue="fr"):
    """Images d'origine (avant prétraitement) tirées au hasard dans chaque classe, avec leur taille."""
    m = pd.read_csv(manifeste)
    rng = random.Random(seed)
    fig, axes = plt.subplots(len(CLASSES), n_par_classe, figsize=(2.4 * n_par_classe, 2.6 * len(CLASSES)))
    for axes_ligne, classe in zip(axes, CLASSES):
        chemins = m.loc[m["classe"] == classe, "chemin"].tolist()
        for ax, c in zip(axes_ligne, rng.sample(chemins, n_par_classe)):
            with Image.open(absolu(c)) as img:
                ax.imshow(img.convert("L"), cmap="gray")
                ax.set_title(f"{img.width} × {img.height}", fontsize=9)
            ax.set_xticks([]); ax.set_yticks([])
        axes_ligne[0].set_ylabel(classe, fontsize=12, fontweight="bold")
    fig.suptitle("Training examples by class (original image and its size)" if langue == "en"
                 else "Exemples du train par classe (image d'origine et sa taille)", fontsize=14)
    fig.tight_layout()
    return _sauver(fig, chemin)


def batch_augmente(loader, mean, std, chemin, n=16, langue="fr"):
    """Un batch du train après augmentation, dé-normalisé pour l'affichage (mode gris)."""
    x, y = next(iter(loader))
    colonnes = 8
    fig, axes = plt.subplots((n + colonnes - 1) // colonnes, colonnes, figsize=(18, 2.9 * ((n + colonnes - 1) // colonnes)))
    for ax in axes.flat:
        ax.axis("off")
    for ax, img, lbl in zip(axes.flat, x[:n], y[:n]):
        ax.imshow(img.squeeze(0) * std + mean, cmap="gray", vmin=0, vmax=1)
        ax.set_title(CLASSES[int(lbl)], fontsize=9)
    fig.suptitle("Augmented training batch (resolution degradation, affine, contrast, mirror)" if langue == "en"
                 else "Batch d'entraînement augmenté (dégradation de résolution, affine, contraste, miroir)", fontsize=13)
    fig.tight_layout(h_pad=1.5)
    return _sauver(fig, chemin)


def courbes_entrainement(phases, chemin, titre="Entraînement", langue="fr"):
    """
    phases : liste de dicts {"nom", "train_loss", "val_loss", "val_f1", "best_epoch"} (best_epoch numérotée à
    partir de 1 dans la phase). Les phases sont mises bout à bout, séparées par un trait vertical.
    """
    en = langue == "en"
    fig, (ax_loss, ax_f1) = plt.subplots(1, 2, figsize=(13, 4.5))
    debut = 0
    couleurs = matplotlib.colormaps["tab10"]
    for i, ph in enumerate(phases):
        ep = list(range(debut + 1, debut + len(ph["train_loss"]) + 1))
        c = couleurs(i)
        ax_loss.plot(ep, ph["train_loss"], "--", color=c, label=f"{ph['nom']} : train")
        ax_loss.plot(ep, ph["val_loss"], "-", color=c, label=f"{ph['nom']} : {'validation' if en else 'val'}")
        ax_f1.plot(ep, ph["val_f1"], "-o", color=c, markersize=3, label=ph["nom"])
        if ph.get("best_epoch"):
            b = debut + ph["best_epoch"]
            for ax in (ax_loss, ax_f1):
                ax.axvline(b, color=c, linestyle=":", linewidth=1)
            ax_f1.annotate("best epoch" if en else "meilleure epoch", (b, ph["val_f1"][ph["best_epoch"] - 1]),
                           textcoords="offset points", xytext=(-40, -18), fontsize=8, color=c)
        if i > 0:
            for ax in (ax_loss, ax_f1):
                ax.axvline(debut + 0.5, color="grey", linewidth=1)
        debut += len(ph["train_loss"])
    ax_loss.set_title("Loss (weighted)" if en else "Loss (pondérée)"); ax_loss.set_xlabel("epoch"); ax_loss.set_yscale("log"); ax_loss.legend(fontsize=8)
    ax_f1.set_title("Validation macro-F1" if en else "Macro-F1 validation"); ax_f1.set_xlabel("epoch"); ax_f1.legend(fontsize=8)
    for ax in (ax_loss, ax_f1):
        ax.grid(alpha=0.3)
    fig.suptitle(titre, fontsize=13)
    fig.tight_layout()
    return _sauver(fig, chemin)


def historique_depuis_log(texte):
    """Reconstruit train_loss / val_loss / val_f1 depuis les lignes « Epoch .. » imprimées par fit()."""
    import re
    h = {"train_loss": [], "val_loss": [], "val_f1": [], "best_epoch": None}
    for ligne in texte.splitlines():
        r = re.search(r"Epoch\s+\d+ \| train loss ([\d.]+) \| val loss ([\d.]+) .*\| val F1 ([\d.]+)", ligne)
        if r:
            h["train_loss"].append(float(r[1])); h["val_loss"].append(float(r[2])); h["val_f1"].append(float(r[3]))
        r = re.search(r"Meilleure epoch : (\d+)", ligne)
        if r:
            h["best_epoch"] = int(r[1])
    return h
