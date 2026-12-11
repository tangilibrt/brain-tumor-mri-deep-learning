from common import *
import onnxruntime as ort, shutil, json, struct
MOD = PORTFOLIO / "modele"; TST = PORTFOLIO / "tests"
(MOD / "galerie").mkdir(parents=True, exist_ok=True); (TST / "irm_brutes").mkdir(parents=True, exist_ok=True)
shutil.copy(EXP / "fp16.onnx", MOD / "resnet18_irm.onnx")
m = charger_modele(); W = m.fc.weight.detach().numpy().astype("<f4"); assert W.shape == (4, 512)
(MOD / "resnet18_irm_fc.bin").write_bytes(W.tobytes())
cfg = {"onnx": "resnet18_irm.onnx", "classes": CLASSES, "libelles": ["Gliome", "Méningiome", "Pas de tumeur", "Tumeur hypophysaire"],
       "temperature": 1.245, "seuil": 0.94, "taille": 224, "seuil_bordure": 10, "imagenet_mean": [0.485, 0.456, 0.406],
       "imagenet_std": [0.229, 0.224, 0.225], "fc_poids": "resnet18_irm_fc.bin", "fc_forme": [4, 512]}
(MOD / "resnet18_irm.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
sess = ort.InferenceSession(str(MOD / "resnet18_irm.onnx"), providers=["CPUExecutionProvider"])
def run_onnx(t):
    l, c = sess.run(["logits", "cartes"], {"image": t[None].astype(np.float32)}); return l[0], c[0]
def cam(c, k):
    a = np.maximum(np.tensordot(W[k], c, axes=(0, 0)), 0)
    mn, mx = a.min(), a.max()
    return np.zeros((7, 7)) if mx == mn else (a - mn) / (mx - mn)
df = lire("test"); X = np.load(EXP / "X_test.npy"); L = np.load(EXP / "L_torch_test.npy")
P = softmax(L); pred = P.argmax(1); conf = P.max(1)
Lo = np.stack([run_onnx(X[i])[0] for i in range(len(X))]); Po = softmax(Lo); po = Po.argmax(1); co = Po.max(1)
rng = np.random.RandomState(0)
okm = (po == pred) & (np.abs(co - SEUIL) >= 0.01)
lab = df.label.values
choix = []
for k in range(4):
    c = np.where((lab == k) & (pred == k) & (conf >= .99) & okm)[0]; choix += list(rng.choice(c, 2, replace=False))
c = np.where((lab == pred) & (conf >= .60) & (conf <= .90) & okm)[0]; choix.append(int(rng.choice(c)))
fails = np.where((lab != 2) & (pred == 2) & (conf >= SEUIL) & okm)[0]
choix += list(rng.choice(fails, 3, replace=False))
order = rng.permutation(len(choix)); choix = [int(choix[i]) for i in order]
gal = []
for n, i in enumerate(choix, 1):
    f = f"irm_{n:02d}.png"; shutil.copy(df.p224.iloc[i], MOD / "galerie" / f)
    gal.append({"fichier": f, "vraie_classe": CLASSES[lab[i]], "prediction": CLASSES[pred[i]], "probabilites": [round(float(x), 6) for x in P[i]],
                "confiance": round(float(conf[i]), 6), "cas_echec": bool(lab[i] != 2 and pred[i] == 2 and conf[i] >= SEUIL), "hash": df.hash.iloc[i]})
(MOD / "galerie" / "galerie.json").write_text(json.dumps(gal, ensure_ascii=False, indent=1), encoding="utf-8")
# brutes
info = []
for i in range(len(df)):
    im = Image.open(absolu(df.chemin.iloc[i])); info.append((im.size, im.mode))
df["taille"] = [a for a, b in info]; df["mode"] = [b for a, b in info]
print(df.groupby(["taille", "mode"]).size().sort_values(ascending=False).head(15))
reste = df[~df.index.isin(choix) & okm]
sel = []
def prendre(sub, n=1):
    sub = sub[~sub.index.isin(sel)]
    if len(sub): sel.extend(list(rng.choice(sub.index, min(n, len(sub)), replace=False)))
prendre(reste[reste["mode"] == "RGB"])
prendre(reste[(reste.taille == (512, 512))], 2)
nn = reste[reste.label == 2]; prendre(nn.assign(s=nn.taille.map(lambda t: t[0] * t[1])).nsmallest(25, "s"), 2)
tailles = reste.taille.value_counts().index.tolist()
for t in tailles:
    if len(sel) >= 10: break
    prendre(reste[reste.taille == t])
sel = [int(i) for i in sel[:10]]
print("sel", [(df.classe[i], df.taille[i], df["mode"][i]) for i in sel])
pos = [r * 224 + c for r in (32, 72, 112, 152, 192) for c in (40, 112, 184)] + [112 * 224 + 60, 112 * 224 + 164, 60 * 224 + 112, 164 * 224 + 112, 100 * 224 + 100]
assert len(pos) == 20 and 112 * 224 + 112 in pos and max(pos) < 224 * 224
def entree(chem, type_, vraie, taille):
    if type_ == "galerie":
        g = np.asarray(Image.open(chem).convert("L"))
    else:
        g = np.asarray(donnees.pretraiter_image(chem))
    t = gris_vers_tenseur(g)
    with torch.no_grad(): lt = m(torch.from_numpy(t[None])).numpy()[0]
    l, c = run_onnx(t); p = softmax(l); k = int(p.argmax())
    e = {"type": type_, "vraie_classe": vraie, "taille_origine": list(taille),
         "tenseur": {"moyenne": float(t.mean()), "ecart_type": float(t.std()), "valeurs": [float(x) for x in t.reshape(-1)[pos]]},
         "logits": [float(x) for x in l], "logits_pytorch": [float(x) for x in lt], "probabilites": [float(x) for x in p],
         "classe_predite": CLASSES[k], "cam": [float(x) for x in cam(c, k).reshape(-1)]}
    if type_ == "brute":
        e["gris224"] = {"moyenne": float(g.mean()), "valeurs": [int(x) for x in g.reshape(-1)[pos]]}
    return e
ent = []
for g in gal:
    e = entree(MOD / "galerie" / g["fichier"], "galerie", g["vraie_classe"], (224, 224)); e = {"fichier": "../modele/galerie/" + g["fichier"], **e}; ent.append(e)
for n, i in enumerate(sel, 1):
    f = f"brute_{n:02d}.jpg"; shutil.copyfile(absolu(df.chemin.iloc[i]), TST / "irm_brutes" / f)
    ent.append({"fichier": "irm_brutes/" + f, **entree(absolu(df.chemin.iloc[i]), "brute", df.classe.iloc[i], df.taille[i])})
ref = {"positions_plates_tenseur": pos, "positions_plates_gris224": pos, "temperature": T, "seuil": SEUIL, "classes": CLASSES, "entrees": ent}
(TST / "irm_reference.json").write_text(json.dumps(ref, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(ent), "entrees")
print("max ecart cartes fp16 vs fp32 non verifie ici; ecart logits torch/onnx max:", max(np.abs(np.array(e["logits"]) - np.array(e["logits_pytorch"])).max() for e in ent))
print([(g["vraie_classe"], g["prediction"], g["confiance"], g["cas_echec"]) for g in gal])
