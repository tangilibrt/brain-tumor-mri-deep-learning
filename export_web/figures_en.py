"""Regenere les figures d'evaluation (etapes 7 et 8 de notebooks/training.ipynb) avec textes fr ou en.

Usage : .venv/Scripts/python.exe export_web/figures_en.py <fr|en> <dossier_sortie>
Meme code, memes donnees que le notebook ; seuls les textes changent. En 'fr', la sortie doit etre identique
pixel pour pixel aux PNG existants (controle de fidelite).
"""
import sys
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.metrics import ConfusionMatrixDisplay

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
from src.donnees import get_loaders, absolu  # noqa: E402
from src.model import creer_resnet18  # noqa: E402
from pytorch_grad_cam import GradCAM  # noqa: E402
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget  # noqa: E402
from pytorch_grad_cam.utils.image import show_cam_on_image  # noqa: E402

LANG, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
EN = LANG == "en"

PROCESSED_DIR = ROOT_DIR / "data" / "processed"
MODELS_DIR = ROOT_DIR / "models"
CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
MEAN, STD = 0.1943, 0.1810
T_VAL, SEUIL_TEST = 1.245, 0.94
RUN = "resnet18_finetune"

random.seed(0); np.random.seed(0); torch.manual_seed(0)
torch.backends.cudnn.deterministic = True
torch.backends.cudnn.benchmark = False
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = creer_resnet18(geler=False).to(device)
model.load_state_dict(torch.load(MODELS_DIR / "resNet18_finetune.pt", map_location=device))
model.eval()

_, val_loader, test_loader = get_loaders(PROCESSED_DIR, MEAN, STD, mode="imagenet", num_workers=0)
val_df = pd.read_csv(PROCESSED_DIR / "val.csv")


def passe(loader):
    ls, ys = [], []
    with torch.no_grad():
        for x, y in loader:
            ls.append(model(x.to(device)).cpu()); ys.append(y)
    return torch.cat(ls), torch.cat(ys).numpy()


# ---------- validation ----------
logits, y_true = passe(val_loader)
probas = torch.softmax(logits, dim=1)
conf, y_pred = probas.max(dim=1)
conf, y_pred = conf.numpy(), y_pred.numpy()
assert (val_df["label"].to_numpy() == y_true).all()
erreurs = np.where(y_true != y_pred)[0]
print("val : erreurs", len(erreurs), list(erreurs))


def image_224(i):
    return Image.open(absolu(val_df.loc[i, "chemin_224"])).convert("L")


# erreurs
cols = 4
rows = max(1, int(np.ceil(len(erreurs) / cols)))
fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 5 * rows), squeeze=False)
for ax in axes.flat:
    ax.axis("off")
for ax, i in zip(axes.flat, erreurs):
    ax.imshow(image_224(i), cmap="gray")
    ax.set_title(f"{CLASSES[y_true[i]]} → {CLASSES[y_pred[i]]} ({conf[i]:.0%})", fontsize=11)
fig.suptitle(f"resnet18_ft · the {len(erreurs)} validation errors (true → predicted, confidence)" if EN else
             f"resnet18_ft · les {len(erreurs)} erreurs de validation (vrai → prédit, confiance)", fontsize=14)
plt.tight_layout()
fig.savefig(OUT / "erreurs_resnet18_ft.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# Grad-CAM
cam = GradCAM(model=model, target_layers=[model.layer4[-1]])


def carte(i, classe):
    x = val_loader.dataset[i][0].unsqueeze(0).to(device)
    return cam(input_tensor=x, targets=[ClassifierOutputTarget(int(classe))])[0]


def superposer(i, c):
    img = np.asarray(image_224(i), dtype=np.float32) / 255
    return show_cam_on_image(np.stack([img] * 3, axis=-1), c, use_rgb=True)


rng = np.random.default_rng(0)
correctes = {k: np.where((y_true == k) & (y_pred == k))[0] for k in range(4)}
fig, axes = plt.subplots(4, 8, figsize=(20, 10.5))
for ax in axes.flat:
    ax.axis("off")
choix_log = {}
for k in range(4):
    choix = rng.choice(correctes[k], size=min(4, len(correctes[k])), replace=False)
    choix_log[CLASSES[k]] = [int(c) for c in choix]
    for j, i in enumerate(choix):
        axes[k, 2 * j].imshow(image_224(i), cmap="gray")
        axes[k, 2 * j + 1].imshow(superposer(i, carte(i, k)))
        axes[k, 2 * j + 1].set_title(f"{conf[i]:.0%}", fontsize=9)
    axes[k, 0].set_title(CLASSES[k], fontsize=13, fontweight="bold", loc="left")
fig.suptitle("Grad-CAM · correctly classified images (MRI | map of the predicted class)" if EN else
             "Grad-CAM · images bien classées (IRM | carte de la classe prédite)", fontsize=15)
plt.tight_layout()
fig.savefig(OUT / "gradcam_correctes.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("grille gradcam indices :", choix_log)

fig, axes = plt.subplots(len(erreurs), 3, figsize=(10, 3.4 * len(erreurs)), squeeze=False)
for ligne, i in enumerate(erreurs):
    axes[ligne, 0].imshow(image_224(i), cmap="gray")
    axes[ligne, 0].set_title(f"{CLASSES[y_true[i]]} → {CLASSES[y_pred[i]]} ({conf[i]:.0%})", fontsize=10)
    axes[ligne, 1].imshow(superposer(i, carte(i, y_true[i])))
    axes[ligne, 1].set_title(f"map \"{CLASSES[y_true[i]]}\" (true)" if EN else
                             f"carte « {CLASSES[y_true[i]]} » (vraie)", fontsize=10)
    axes[ligne, 2].imshow(superposer(i, carte(i, y_pred[i])))
    axes[ligne, 2].set_title(f"map \"{CLASSES[y_pred[i]]}\" (predicted)" if EN else
                             f"carte « {CLASSES[y_pred[i]]} » (prédite)", fontsize=10)
    for ax in axes[ligne]:
        ax.axis("off")
plt.tight_layout()
fig.savefig(OUT / "gradcam_erreurs.png", dpi=150, bbox_inches="tight")
plt.close(fig)


# calibration
def fiabilite(probas, y, n_tranches=10):
    c, p = probas.max(dim=1)
    c, p = c.numpy(), p.numpy()
    tranche = np.digitize(c, np.linspace(0, 1, n_tranches + 1)[1:-1])
    ece, lignes = 0.0, []
    for b in range(n_tranches):
        m = tranche == b
        if not m.any():
            continue
        acc_b, conf_b = (p[m] == y[m]).mean(), c[m].mean()
        ece += m.mean() * abs(acc_b - conf_b)
        lignes.append((conf_b, acc_b, m.sum()))
    return ece, np.array(lignes)


T = nn.Parameter(torch.ones(1))
optim_T = torch.optim.LBFGS([T], lr=0.01, max_iter=200)
y_t = torch.tensor(y_true)
ce = nn.CrossEntropyLoss()


def closure():
    optim_T.zero_grad()
    perte = ce(logits / T, y_t)
    perte.backward()
    return perte


optim_T.step(closure)
T_val = T.item()
print(f"T appris = {T_val:.4f} (notebook : {T_VAL})")
assert abs(T_val - T_VAL) < 0.002
probas_cal = torch.softmax(logits / T_val, dim=1)
ece_avant, tr_avant = fiabilite(probas, y_true)
ece_apres, tr_apres = fiabilite(probas_cal, y_true)
print(f"ECE {ece_avant:.4f} -> {ece_apres:.4f}")

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for ax, (titre, tr, ece) in zip(axes, [("Before" if EN else "Avant", tr_avant, ece_avant),
                                       ((f"After (T = {T_val:.2f})" if EN else f"Après (T = {T_val:.2f})"), tr_apres, ece_apres)]):
    ax.plot([0, 1], [0, 1], "--", color="grey", label="perfect calibration" if EN else "calibration parfaite")
    ax.plot(tr[:, 0], tr[:, 1], "o-", label="model" if EN else "modèle")
    for cf, acc, n in tr:
        ax.annotate(f"{int(n)}", (cf, acc), textcoords="offset points", xytext=(4, -12), fontsize=8)
    ax.set(xlim=(0, 1.02), ylim=(0, 1.02), xlabel="mean confidence" if EN else "confiance moyenne", ylabel="accuracy",
           title=f"{titre} · ECE {ece:.3f}")
    ax.legend(loc="upper left")
fig.suptitle("Reliability diagram · validation (numbers = images per bin; ECE = expected calibration error)" if EN else
             "Diagramme de fiabilité · validation (chiffres = images par tranche)", fontsize=14)
plt.tight_layout()
fig.savefig(OUT / "calibration_resnet18_ft.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# seuil de doute
conf_cal = probas_cal.max(dim=1).values.numpy()
seuils = np.linspace(0.5, 0.99, 50)
couverture = np.array([(conf_cal >= s).mean() for s in seuils])
acc_couverte = np.array([(y_pred[conf_cal >= s] == y_true[conf_cal >= s]).mean() if (conf_cal >= s).any() else np.nan
                         for s in seuils])
parfait = np.where(acc_couverte == 1.0)[0]
SEUIL = seuils[parfait[0]] if len(parfait) else seuils[np.nanargmax(acc_couverte)]
renvoyes = conf_cal < SEUIL
print(f"Seuil {SEUIL:.4f} | renvoyes {renvoyes.sum()}/{len(conf_cal)} | couverture {1 - renvoyes.mean():.4f}")
assert f"{SEUIL:.2f}" == f"{SEUIL_TEST:.2f}"

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(seuils, acc_couverte, label="accuracy on covered cases" if EN else "accuracy sur les cas couverts")
ax.plot(seuils, couverture, label="coverage (share of cases the model answers)" if EN else
        "couverture (part des cas où le modèle répond)")
ax.axvline(SEUIL, ls="--", color="grey", label=f"chosen threshold {SEUIL:.2f}" if EN else f"seuil retenu {SEUIL:.2f}")
ax.set(xlabel="confidence threshold (calibrated)" if EN else "seuil de confiance (calibrée)",
       ylim=(min(0.9, np.nanmin(couverture) - 0.02), 1.005),
       title="Doubt threshold: \"human review required\" below the threshold" if EN else
       "Seuil de doute : « avis humain requis » sous le seuil")
ax.legend(loc="lower left")
plt.tight_layout()
fig.savefig(OUT / "seuil_doute_resnet18_ft.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# ---------- test : matrice de confusion ----------
logits_t, y_true_t = passe(test_loader)
probas_t = torch.softmax(logits_t / T_VAL, dim=1)
_, y_pred_t = probas_t.max(dim=1)
y_pred_t = y_pred_t.numpy()
cm = np.zeros((4, 4), int)
for a, b in zip(y_true_t, y_pred_t):
    cm[a, b] += 1
print("confusion test :", cm.tolist())
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
ConfusionMatrixDisplay.from_predictions(y_true_t, y_pred_t, display_labels=CLASSES, normalize=None,
                                        values_format="d", cmap="Blues", ax=ax1, colorbar=False)
ax1.set_title("Counts" if EN else "Effectifs")
ConfusionMatrixDisplay.from_predictions(y_true_t, y_pred_t, display_labels=CLASSES, normalize="true",
                                        values_format=".1%", cmap="Blues", ax=ax2, colorbar=False)
ax2.set_title("Proportions (diagonal = recall)" if EN else "Proportions (diagonale = rappel)")
fig.suptitle(f"{RUN} · TEST ({len(y_true_t)} images)", fontsize=14)
plt.tight_layout()
fig.savefig(OUT / f"confusion_test_{RUN}.png", dpi=150, bbox_inches="tight")
plt.close(fig)
