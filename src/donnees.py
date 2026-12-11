"""
src/donnees.py : prétraitement, Dataset et DataLoaders du projet IRM.

Utilisation (depuis un notebook, avec la racine du projet dans sys.path) :
    from src.donnees import pretraiter_manifestes, calculer_mean_std, get_loaders
"""
from pathlib import Path
import random

import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageFilter
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

TAILLE = 224
SEUIL_BORDURE = 10                      # pixels > 10 = cerveau (le noir des JPEG n'est jamais exactement 0)
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)

ROOT_DIR = Path(__file__).resolve().parent.parent      # src/donnees.py → racine du projet

def absolu(chemin):
    return ROOT_DIR / chemin


def relatif(chemin):
    """Chemin relatif à la racine (portable entre machines) ; absolu s'il est hors du projet."""
    chemin = Path(chemin).resolve()
    try:
        return chemin.relative_to(ROOT_DIR).as_posix()
    except ValueError:
        return str(chemin)

# ------------------------------------------------------------------ prétraitement (une seule fois)

def recadrer(img, seuil=SEUIL_BORDURE):
    """Retire les bordures sombres : boîte englobante des pixels > seuil. Image vide → inchangée."""
    a = np.asarray(img)
    lignes, colonnes = np.nonzero(a > seuil)
    if lignes.size == 0:
        return img
    return img.crop((int(colonnes.min()), int(lignes.min()), int(colonnes.max()) + 1, int(lignes.max()) + 1))


def carre(img):
    """Complète en carré avec du noir, image centrée : aucune déformation."""
    w, h = img.size
    n = max(w, h)
    fond = Image.new("L", (n, n), 0)
    fond.paste(img, ((n - w) // 2, (n - h) // 2))
    return fond


def pretraiter_image(chemin, taille=TAILLE):
    """gris → recadrage → carré → taille × taille."""
    img = Image.open(chemin).convert("L")
    img = carre(recadrer(img))
    return img.resize((taille, taille), Image.Resampling.LANCZOS)


def pretraiter_manifestes(processed_dir, taille=TAILLE, noms=("train", "val", "test")):
    """
    Écrit chaque image prétraitée dans processed_dir/images_<taille>/<hash>.png
    et ajoute la colonne chemin_<taille> aux manifestes. Ne refait pas une image déjà écrite.
    """
    processed_dir = Path(processed_dir)
    dossier = processed_dir / f"images_{taille}"
    dossier.mkdir(parents=True, exist_ok=True)
    colonne = f"chemin_{taille}"
    for nom in noms:
        chemin_csv = processed_dir / f"{nom}.csv"
        m = pd.read_csv(chemin_csv)
        sorties = []
        for chemin, h in zip(m["chemin"], m["hash"]):
            sortie = dossier / f"{h}.png"
            if not sortie.exists():
                pretraiter_image(absolu(chemin), taille).save(sortie)
            sorties.append(relatif(sortie))
        m[colonne] = sorties
        m.to_csv(chemin_csv, index=False)
        print(f"{nom:5s} {len(m):5d} images → {dossier.name}/")


def calculer_mean_std(manifeste_train, taille=TAILLE):
    """μ et σ des pixels (entre 0 et 1) sur le train prétraité, sans augmentation."""
    m = pd.read_csv(manifeste_train)
    somme, somme_carres, n = 0.0, 0.0, 0
    for chemin in m[f"chemin_{taille}"]:
        a = np.asarray(Image.open(absolu(chemin)), dtype=np.float64) / 255.0
        somme += a.sum()
        somme_carres += (a ** 2).sum()
        n += a.size
    mean = somme / n
    std = (somme_carres / n - mean ** 2) ** 0.5
    return float(mean), float(std)


# ------------------------------------------------------------------ augmentation

class DegradationResolution:
    """Contre le biais de source : réduit puis ré-agrandit l'image, parfois avec un léger flou.
    La netteté devient aléatoire pour toutes les classes, donc inutile pour deviner la classe."""

    def __init__(self, taille=TAILLE, mini=112, p=0.5, p_flou=0.2):
        self.taille, self.mini, self.p, self.p_flou = taille, mini, p, p_flou

    def __call__(self, img):
        if random.random() < self.p:
            s = random.randint(self.mini, self.taille)
            img = img.resize((s, s), Image.Resampling.BILINEAR).resize((self.taille, self.taille), Image.Resampling.BILINEAR)
        if random.random() < self.p_flou:
            img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.3, 1.0)))
        return img


def get_transforms(mean, std, train, mode="gris", taille=TAILLE):
    """
    mode="gris"     : 1 canal, normalisé avec mean / std du train (baseline)
    mode="imagenet" : canal gris répété en 3, normalisation ImageNet (modèles pré-entraînés)
    """
    etapes = []
    if train:
        etapes += [
            DegradationResolution(taille),
            transforms.RandomAffine(degrees=10, translate=(0.05, 0.05), scale=(0.9, 1.1)),
            transforms.ColorJitter(brightness=0.1, contrast=0.1),
            transforms.RandomHorizontalFlip(),
        ]
    if mode == "imagenet":
        etapes += [transforms.Grayscale(num_output_channels=3), transforms.ToTensor(),
                   transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)]
    else:
        etapes += [transforms.ToTensor(), transforms.Normalize((mean,), (std,))]
    return transforms.Compose(etapes)


# ------------------------------------------------------------------ Dataset et DataLoaders

class IRMDataset(Dataset):
    """Lit un manifeste CSV : une ligne = une image prétraitée et son label."""

    def __init__(self, manifeste, transform=None, taille=TAILLE):
        m = pd.read_csv(manifeste)
        self.chemins = [absolu(c) for c in m[f"chemin_{taille}"]]
        self.labels = m["label"].tolist()
        self.classes = sorted(m["classe"].unique())
        self.transform = transform

    def __len__(self):
        return len(self.chemins)

    def __getitem__(self, index):
        img = Image.open(self.chemins[index]).convert("L")
        if self.transform:
            img = self.transform(img)
        return img, self.labels[index]


def get_loaders(processed_dir, mean, std, mode="gris", batch_size=32, num_workers=2, taille=TAILLE, seed=0):
    processed_dir = Path(processed_dir)
    ds = {
        "train": IRMDataset(processed_dir / "train.csv", get_transforms(mean, std, True, mode, taille), taille),
        "val": IRMDataset(processed_dir / "val.csv", get_transforms(mean, std, False, mode, taille), taille),
        "test": IRMDataset(processed_dir / "test.csv", get_transforms(mean, std, False, mode, taille), taille),
    }
    options = dict(batch_size=batch_size, num_workers=num_workers, pin_memory=True,
                   persistent_workers=num_workers > 0)
    g = torch.Generator().manual_seed(seed)
    return (
        DataLoader(ds["train"], shuffle=True, generator=g, **options),
        DataLoader(ds["val"], shuffle=False, **options),
        DataLoader(ds["test"], shuffle=False, **options),
    )


def poids_classes(manifeste_train):
    """w_k = N / (K * n_k), dans l'ordre des labels."""
    m = pd.read_csv(manifeste_train)
    effectifs = m["label"].value_counts().sort_index()
    return torch.tensor((len(m) / (len(effectifs) * effectifs)).to_numpy(), dtype=torch.float32)