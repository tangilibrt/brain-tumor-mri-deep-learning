import copy
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import f1_score, recall_score, classification_report
from torchvision import models


def loss_function(logits, target, weights, device):
    return nn.CrossEntropyLoss(weights.to(device))(logits, target)

class CNN(nn.Module):
    def __init__(self, p_dropout=0.0, use_bn=False):
        super().__init__()
        self.convolution1 = nn.Conv2d(in_channels=1, out_channels=32, kernel_size=3, padding=1, bias=not use_bn)
        self.convolution2 = nn.Conv2d(in_channels=32, out_channels=64, kernel_size=3, padding=1, bias=not use_bn)
        self.convolution3 = nn.Conv2d(in_channels=64, out_channels=128, kernel_size=3, padding=1, bias=not use_bn)
        self.convolution4 = nn.Conv2d(in_channels=128, out_channels=256, kernel_size=3, padding=1, bias=not use_bn)
        self.convolution5 = nn.Conv2d(in_channels=256, out_channels=256, kernel_size=3, padding=1, bias=not use_bn)
        self.relu = nn.ReLU()
        self.pool = nn.MaxPool2d(2)
        self.flatten = nn.Flatten()
        self.linear = nn.Linear(256,4)
        self.dropout = nn.Dropout(p_dropout)
        self.bn1 = nn.BatchNorm2d(32) if use_bn else nn.Identity()
        self.bn2 = nn.BatchNorm2d(64) if use_bn else nn.Identity()
        self.bn3 = nn.BatchNorm2d(128) if use_bn else nn.Identity()
        self.bn4 = nn.BatchNorm2d(256) if use_bn else nn.Identity()
        self.bn5 = nn.BatchNorm2d(256) if use_bn else nn.Identity()
        self.gap = nn.AdaptiveAvgPool2d(1)

    def forward(self, x):
        """Architecture (entrée : IRM en niveaux de gris, 224 × 224)

        (B, 1, 224, 224)
          │  Conv2d(1 → 32, k=3, p=1) + BatchNorm + ReLU, MaxPool2d(2)
          ▼
        (B, 32, 112, 112)
          │  Conv2d(32 → 64, k=3, p=1) + BatchNorm + ReLU, MaxPool2d(2)
          ▼
        (B, 64, 56, 56)
          │  Conv2d(64 → 128, k=3, p=1) + BatchNorm + ReLU, MaxPool2d(2)
          ▼
        (B, 128, 28, 28)
          │  Conv2d(128 → 256, k=3, p=1) + BatchNorm + ReLU, MaxPool2d(2)
          ▼
        (B, 256, 14, 14)
          │  Conv2d(256 → 256, k=3, p=1) + BatchNorm + ReLU, MaxPool2d(2)
          ▼
        (B, 256, 7, 7)
          │  AdaptiveAvgPool2d(1) : chaque carte 7 × 7 → sa moyenne
          ▼
        (B, 256, 1, 1)
          │  Flatten
          ▼
        (B, 256)
          │  Dropout(p) + Linear(256 → 4)
          ▼
        (B, 4) : 4 logits (glioma, meningioma, notumor, pituitary)
        """
        x = self.pool(self.relu(self.bn1(self.convolution1(x))))  # (B, 32, 112, 112)
        x = self.pool(self.relu(self.bn2(self.convolution2(x))))  # (B, 64, 56, 56)
        x = self.pool(self.relu(self.bn3(self.convolution3(x))))  # (B, 128, 28, 28)
        x = self.pool(self.relu(self.bn4(self.convolution4(x))))  # (B, 256, 14, 14)
        x = self.pool(self.relu(self.bn5(self.convolution5(x))))  # (B, 256, 7, 7)
        x = self.gap(x)  # (B, 256, 1, 1)
        x = self.flatten(x)  # (B, 256)
        x = self.dropout(x)  # (B, 256), neurones éteints au hasard en train()
        x = self.linear(x)  # (B, 4) logits, sans ReLU
        return x


def train_one_epoch(model, device, train_loader, optimizer,loss_fn, weights):
    model.to(device)
    model.train()
    total_loss = 0.0
    for batch_idx, (data, target) in enumerate(train_loader):
        data, target = data.to(device), target.to(device)
        optimizer.zero_grad()
        logits = model(data)
        loss = loss_fn(logits, target, weights, device)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()* data.size(0)
    return total_loss / len(train_loader.dataset)

def evaluate(model, device, test_loader, loss_fn, weights):
    model.to(device)
    model.eval()
    test_loss = 0
    correct = 0
    liste_logits = []
    liste_targets = []
    with torch.no_grad():
        for data, target in test_loader:
            data, target = data.to(device), target.to(device)
            logits = model(data)
            test_loss += loss_fn(logits, target, weights, device).item() * data.size(0)
            correct += (torch.argmax(logits, dim=1) == target).sum().item()

            liste_logits.append(torch.argmax(logits,dim=1).cpu())
            liste_targets.append(target.cpu())

    n = len(test_loader.dataset)

    macro_f1 = f1_score(torch.cat(liste_targets).numpy(), torch.cat(liste_logits).numpy(), average='macro')
    rappel = recall_score(torch.cat(liste_targets).numpy(), torch.cat(liste_logits).numpy(), average=None, labels=[0, 1, 2, 3], zero_division=0)
    return test_loss / n, correct / n, macro_f1, rappel


def fit(model, optimizer, train_loader, val_loader, loss_fn, device, weights,
        n_epochs=15, patience=3, scheduler=None, verbose=True):
    """
    Entraîne avec early stopping sur la loss de validation.
    Recharge les meilleurs poids à la fin (le modèle est modifié sur place).
    Renvoie l'historique, avec la meilleure epoch (numérotée à partir de 1).
    """
    historique = {"train_loss": [], "val_loss": [], "val_accuracy": [], "val_f1": [], "val_rappel" : [], "lr": [], "duree": []}
    best_loss = float("inf")
    best_weights = None
    best_epoch = None
    sans_progres = 0

    for epoch in range(1, n_epochs + 1):
        debut = time.time()
        lr = optimizer.param_groups[0]["lr"]          # le lr utilisé pendant cette epoch
        train_loss = train_one_epoch(model=model, device=device, train_loader=train_loader,
                                     optimizer=optimizer, loss_fn=loss_fn, weights=weights)
        val_loss, val_acc, val_f1, val_rappel = evaluate(model=model, device=device, test_loader=val_loader,
                                             loss_fn=loss_fn, weights=weights)
        duree = time.time() - debut

        historique["train_loss"].append(train_loss)
        historique["val_loss"].append(val_loss)
        historique["val_accuracy"].append(val_acc)
        historique["val_f1"].append(val_f1)
        historique["lr"].append(lr)
        historique["duree"].append(duree)
        historique["val_rappel"].append(val_rappel)

        marque = ""
        if val_loss < best_loss:
            best_loss = val_loss
            best_weights = copy.deepcopy(model.state_dict())   # vraie copie, pas des références
            best_epoch  = epoch
            sans_progres = 0
            marque = "  <- meilleur"
        else:
            sans_progres += 1

        if verbose:
            print(f"Epoch {epoch:2d} | train loss {train_loss:.4f} | val loss {val_loss:.4f} "
                  f"| val acc {val_acc:.2%} | val F1 {val_f1:.3f} | lr {lr:.1e} | {duree:.1f} s{marque}")

        if scheduler is not None:
            scheduler.step()

        if sans_progres >= patience:
            if verbose:
                print(f"Early stopping : {patience} epochs sans amélioration")
            break

    if best_weights is None:                 # val loss NaN à chaque epoch : rien à recharger
        raise RuntimeError("Aucune epoch valide : la val loss n'a jamais été finie (NaN/inf).")
    model.load_state_dict(best_weights)      # sur place : pas de réaffectation
    historique["best_epoch"] = best_epoch
    if verbose:
        print(f"Meilleure epoch : {best_epoch} (val loss {best_loss:.4f})")
    return historique

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]


def enregistrer_run(chemin_csv, run, modele, reglages, val_loss, val_acc, val_f1, rappel, best_epoch, duree_s):
    """Ajoute une ligne (un run) à la fin de resultats.csv, sans écraser les précédents."""
    chemin_csv = Path(chemin_csv)
    chemin_csv.parent.mkdir(parents=True, exist_ok=True)

    ligne = {
        "run": run,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modele": modele,
        "reglages": reglages,
        "val_loss": round(float(val_loss), 4),
        "val_acc": round(float(val_acc), 4),
        "val_f1": round(float(val_f1), 4),
        **{f"rappel_{c}": round(float(r), 4) for c, r in zip(CLASSES, rappel)},   # une colonne par classe
        "best_epoch": best_epoch,
        "duree_s": round(float(duree_s)),
    }
    pd.DataFrame([ligne]).to_csv(chemin_csv, mode="a", header=not chemin_csv.exists(), index=False)
    return ligne

def creer_resnet18(geler=True):
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    if geler:
        for param in model.parameters():
            param.requires_grad = False
    model.fc = nn.Linear(model.fc.in_features, 4)
    return model

