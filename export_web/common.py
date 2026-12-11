import sys, json
from pathlib import Path
import numpy as np, pandas as pd, torch
from PIL import Image
PROJET = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJET)); sys.path.insert(0, str(PROJET / "src"))
import donnees
from donnees import absolu
from model import creer_resnet18
PORTFOLIO = Path(r"C:\Users\tangu\PycharmProjects\tangilibrt.github.io")
CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
T, SEUIL = 1.245, 0.94
MEAN = np.array([0.485, 0.456, 0.406], np.float32).reshape(3, 1, 1)
STD = np.array([0.229, 0.224, 0.225], np.float32).reshape(3, 1, 1)
EXP = Path(__file__).resolve().parent

def charger_modele():
    m = creer_resnet18(geler=False)
    m.load_state_dict(torch.load(PROJET / "models" / "resNet18_finetune.pt", map_location="cpu"))
    return m.eval()

class Wrapper(torch.nn.Module):
    def __init__(self, m):
        super().__init__(); self.m = m
    def forward(self, x):
        m = self.m
        x = m.maxpool(m.relu(m.bn1(m.conv1(x))))
        c = m.layer4(m.layer3(m.layer2(m.layer1(x))))
        l = m.fc(torch.flatten(m.avgpool(c), 1))
        return l, c

def gris_vers_tenseur(a):  # a: uint8 HxW
    g = a.astype(np.float32) / 255.0
    t = np.repeat(g[None], 3, 0)
    return ((t - MEAN) / STD).astype(np.float32)

def tenseur_png(chemin):
    return gris_vers_tenseur(np.asarray(Image.open(chemin).convert("L")))

def softmax(l, t=T):
    z = l / t; z = z - z.max(-1, keepdims=True); e = np.exp(z); return e / e.sum(-1, keepdims=True)

def lire(nom):
    df = pd.read_csv(PROJET / "data" / "processed" / f"{nom}.csv")
    df["p224"] = df.chemin_224.map(lambda p: absolu(p))
    return df

def metriques(labels, preds):
    labels = np.asarray(labels); preds = np.asarray(preds)
    tum = labels != 2
    VP = int((preds[tum] != 2).sum()); FN = int(tum.sum() - VP)
    VN = int((preds[~tum] == 2).sum()); FP = int((~tum).sum() - VN)
    f1 = []
    for k in range(4):
        tp = ((preds == k) & (labels == k)).sum(); fp = ((preds == k) & (labels != k)).sum(); fn = ((preds != k) & (labels == k)).sum()
        f1.append(2 * tp / (2 * tp + fp + fn))
    return dict(sens=VP / (VP + FN), spec=VN / (VN + FP), macro_f1=float(np.mean(f1)), VP=VP, FN=FN, VN=VN, FP=FP, acc=float((preds == labels).mean()))

def predire_sans_seuil(l):
    return l.argmax(-1)
