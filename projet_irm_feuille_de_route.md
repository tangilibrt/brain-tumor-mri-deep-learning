# Projet IRM · Aide au diagnostic de tumeurs cérébrales

**Objectif** : classer une IRM cérébrale en 4 classes (gliome, méningiome, pas de tumeur, tumeur hypophysaire) avec un modèle fiable, interprétable et déployable.

**Livrables**
1. Un modèle final évalué une seule fois sur le test, avec ses métriques par classe
2. Un rapport court (fiche modèle) : données, choix, résultats, limites
3. Des cartes Grad-CAM montrant où le modèle regarde
4. Un export ONNX et une démo sur le portfolio (PRJ-03)

**Règle d'or** : `Testing/` n'est utilisé qu'à l'étape 8. Tous les choix se font sur la validation.

---

## Structure du dépôt

```
brain-tumor-mri-deep-learning/
├── data/
│   ├── raw/brain-tumor-mri-dataset/     ← Kaggle, jamais modifié
│   └── processed/                       ← inventaire.csv, manifestes train/val/test
├── src/
│   ├── donnees.py       Dataset, transforms, loaders
│   ├── modeles.py       baseline, modèles pré-entraînés
│   ├── entrainement.py  fit, evaluate, early stopping (repris de mnist_utils)
│   └── evaluation.py    métriques, confusion, calibration, Grad-CAM
├── notebooks/           01_exploration, 02_nettoyage, 03_baseline, ...
├── models/              poids (.pt) + config (.json) de chaque run retenu
├── reports/
│   ├── figures/
│   ├── resultats.csv    une ligne par expérience
│   └── fiche_modele.md
└── README.md
```

Le code réutilisable va dans `src/`, les notebooks ne font qu'appeler et afficher.

---

## Étape 1 · Exploration ✅ terminée

**À produire** : `data/processed/inventaire.csv` (une ligne par image : chemin, split, classe, taille, mode, hash) et les réponses à :

- effectifs et proportions par classe et par split
- modes (gris ou RGB, et si RGB, les 3 canaux sont-ils identiques ?)
- distribution des tailles
- doublons exacts : dans un même split, entre train et test, entre deux classes
- grille d'exemples 4 classes × 6 images : orientation des coupes, bordures, textes incrustés

**Résultats** (détail dans le journal) : modes `L`, `RGB` et `P` mélangés ; 78 % d'images carrées ; aucun doublon exact entre Training et Testing ni entre classes ; **biais de source** : `notumor` en 230 × 244 contre 512 × 512 pour les tumeurs.

---

## Étape 2 · Nettoyage et découpage ✅ terminée

**Tâches**
1. **Doublons exacts** (hash md5) : 187 copies retirées, une image gardée par groupe dans chaque jeu (`drop_duplicates(subset=["hash", "split"])`).
2. **Quasi-doublons** :
   - candidats : `imagehash.phash`, distance de Hamming ≤ 4 (calcul vectorisé avec `np.bitwise_count`)
   - confirmation : corrélation des images 64 × 64 normalisées, **≥ 0,98** dans un même jeu, **≥ 0,95** entre Training et Testing (seuil plus permissif là où une fuite coûte cher)
   - paires regroupées en composantes connexes (`scipy.sparse.csgraph.connected_components`)
   - groupes mélangeant plusieurs classes : **toutes** leurs images retirées (`label contradictoire`)
   - sinon, une image gardée par groupe ; si le groupe touche le test, on garde une image **du test** et on retire celles du train
   - contrôle visuel : groupes = variantes augmentées d'une même IRM. 1 441 images retirées au total (copies exactes comprises), dont 1 187 `notumor`
3. Chaque image écartée garde sa raison dans la colonne `retiree` d'`inventaire.csv` (aucun fichier supprimé dans `data/raw/`).
4. **Validation** : 15 % du Training nettoyé, **stratifiée** par classe (`train_test_split(..., stratify=classe, random_state=0)`).
5. Trois manifestes CSV : `train.csv`, `val.csv`, `test.csv` (chemin, classe, label, hash). **Ne plus relancer le découpage** : toutes les expériences lisent ces fichiers.

✅ Aucun hash commun entre les trois manifestes. Train 3 717 · Val 656 · Test 1 384.

💡 Les quasi-doublons entre train et test sont la première cause de scores irréalistes sur ce type de dataset Kaggle.

---

## Étape 3 · Pipeline de données ✅ terminée

**Tâches**
1. Un `Dataset` qui lit un manifeste CSV (plutôt qu'`ImageFolder`) : c'est ce qui permet d'appliquer le nettoyage.
2. Prétraitement, **fait une fois** et sauvé dans `data/processed/images_224/` :
   - conversion en gris (`convert("L")`) : les modes `L`, `RGB` et `P` sont tous ramenés à un canal
   - recadrage des bordures noires (boîte englobante des pixels > ~10, à cause du bruit JPEG)
   - padding en carré avec du noir, image centrée (même principe que `carre` de MNIST) : aucune déformation
   - redimensionnement à 224 × 224
   - μ et σ calculés sur le **train nettoyé**
3. Augmentation (train seulement) : rotation ±10°, translation ±5 %, zoom 0,9 à 1,1, luminosité et contraste ±10 %, symétrie **horizontale** (les tumeurs peuvent être des deux côtés). Pas de symétrie verticale : un cerveau n'est jamais à l'envers.
   - **contre le biais de source** : réduction puis ré-agrandissement aléatoire (vers une taille entre 112 et 224, puis retour à 224) et léger flou gaussien occasionnel, pour que la netteté ne trahisse plus la classe
4. `DataLoader` : batch 32, `num_workers` à 2 ou 4. Sous Windows, le code qui crée les loaders doit être importé depuis `src/`, pas défini dans le notebook, sinon les workers plantent.

✅ Un batch affiché après augmentation ressemble à des IRM plausibles. Moyenne ≈ 0 et écart-type ≈ 1 sur un batch sans augmentation.

---

## Étape 4 · Baseline ✅ terminée

Un CNN entraîné de zéro : ton `CNN_GAP` avec 4 ou 5 blocs conv + pool (224 → 7), BatchNorm, GAP, dropout.

- AdamW, lr 1e-3, cosinus, early stopping sur la val loss, 30 epochs max
- Graine fixée, `cudnn.deterministic = True`
- **Loss pondérée** contre le déséquilibre (`notumor` = 8,9 % du train) : `CrossEntropyLoss(weight=poids)`, avec $w_k = N / (K \cdot n_k)$ calculé depuis `train.csv`, dans l'ordre des labels (≈ 0,79 / 0,86 / 2,81 / 0,82)
- Sonde de raccourci à faire avant : un arbre de décision sur (largeur, hauteur) d'origine seules prédit-il `notumor` ?

**Résultat** : macro-F1 val **0,950** (50 epochs). Plateau atteint vers l'epoch 40, pas de surapprentissage. Classe faible : meningioma (rappel 0,916).

**À noter dans `resultats.csv`** : nom du run, modèle, réglages, val loss, val accuracy, **macro-F1**, rappel par classe, durée.

$$\text{macro-F1} = \frac{1}{K}\sum_{k=1}^{K} F1_k$$

- $K$ : nombre de classes (4)
- $F1_k$ : F1 de la classe $k$, moyenne harmonique de sa précision et de son rappel

La macro-F1 donne le même poids à chaque classe, même petite : c'est la métrique principale du projet.

---

## Étape 5 · Transfer learning

Un réseau pré-entraîné sur ImageNet, beaucoup plus fort qu'un CNN de zéro sur quelques milliers d'images : ses premières couches savent déjà détecter bords, textures et formes. On les réutilise et on adapte le reste aux IRM.

**Où** : Kaggle (GPU T4), Internet activé pour télécharger les poids. Environ 15 à 25 s par epoch en phase 2.

**Modèles** : `resnet18` d'abord, `efficientnet_b0` ensuite si le temps le permet.

**Cibles** (voir la matrice de confusion de la baseline dans le journal) : macro-F1 val > 0,950, moins de 10 meningioma → pituitary, moins de 5 tumeurs prédites `notumor`.

### Tâche 1 : les données en mode ImageNet

**Outils**
- `get_loaders(PROCESSED_DIR, MEAN, STD, mode="imagenet")` : déjà prêt dans `src/donnees.py`
- En mode `"imagenet"`, le canal gris est répété 3 fois (`Grayscale(num_output_channels=3)`) et normalisé avec μ = 0,485 / 0,456 / 0,406, σ = 0,229 / 0,224 / 0,225 ; les `MEAN` et `STD` passés sont ignorés

**Consigne**

Crée les trois loaders en mode `"imagenet"` et vérifie la forme d'un batch : `(32, 3, 224, 224)`. Vérifie que les 3 canaux d'une image sont identiques.

---

### Tâche 2 : `creer_resnet18` dans `src/model.py`

**Outils**
- `from torchvision import models`
- `models.resnet18(weights=models.ResNet18_Weights.DEFAULT)` : modèle et poids ImageNet
- `p.requires_grad = False` sur chaque paramètre de `model.parameters()` : gèle le réseau
- `model.fc` : la dernière couche (`Linear(512, 1000)`) ; `model.fc.in_features` vaut 512
- `nn.Linear(512, 4)` : la nouvelle tête
- `sum(p.numel() for p in model.parameters() if p.requires_grad)` : nombre de paramètres entraînables
- `torchinfo.summary(model, (1, 3, 224, 224))` (`pip install torchinfo`) : tailles et paramètres couche par couche

**Consigne**

Écris `creer_resnet18(geler=True)` qui charge resnet18 pré-entraîné, gèle tous ses paramètres si `geler` est vrai, **puis** remplace la tête par une `Linear(512, 4)` (une couche créée après le gel reste entraînable).

Vérifications :
1. avec `geler=True`, nombre de paramètres entraînables = **2 052** (512 × 4 + 4) ;
2. avec `geler=False`, environ **11,2 millions** ;
3. un batch passe et donne des logits `(32, 4)`.

---

### Tâche 3 : phase 1, extraction (seule la tête apprend)

**Outils**
- `torch.optim.AdamW(model.fc.parameters(), lr=1e-3, weight_decay=0.01)` : l'optimiseur ne voit que la tête
- `fit`, `loss_function`, `poids_classes` : réutilisés tels quels
- `torch.save(model.state_dict(), MODELS_DIR / "resnet18_phase1.pt")`
- `enregistrer_run(...)`

**Consigne**

Entraîne 5 à 10 epochs. Note le résultat dans `resultats.csv` (run `resnet18_phase1`).

À quoi t'attendre : un score proche de la baseline, voire un peu en dessous. Les filtres ImageNet ne sont pas encore adaptés aux IRM, seule la décision finale a appris.

⚠️ Même gelées, les BatchNorm mettent à jour leurs statistiques en `model.train()`. Sans gravité ici : on laisse.

---

### Tâche 4 : phase 2, fine-tuning (tout le réseau apprend)

**Pourquoi** : en phase 1, seule la tête a appris, au-dessus de filtres faits pour des photos (chats, voitures). Ici on laisse tout le réseau s'adapter aux IRM, mais doucement, pour ne pas effacer ce qu'il sait déjà.

**Outils**
- `p.requires_grad = True` sur tous les paramètres : dégèle
- `model.named_children()` : liste les blocs dans l'ordre (`conv1`, `bn1`, `relu`, `maxpool`, `layer1` … `layer4`, `avgpool`, `fc`)
- `torch.optim.AdamW([{"params": ..., "lr": 1e-5}, {"params": ..., "lr": 1e-4}], weight_decay=0.01)` : un lr par groupe de couches
- `CosineAnnealingLR(optimizer, T_max=N_EPOCHS)` : un **nouveau** scheduler
- `fit(..., patience=8)`

**Consigne**

1. **Garde le modèle de la phase 1** : sa tête a déjà appris, on ne repart pas de zéro.
2. **Dégèle tout** : environ 11,2 M de paramètres entraînables (vérifie).
3. **Crée un nouvel optimiseur** (l'ancien ne connaît que `fc`) avec deux groupes :

| Groupe | Blocs | lr | Raison |
|---|---|---|---|
| Bas | `conv1`, `bn1`, `layer1`, `layer2` | **1e-5** | bords et textures : valables pour toute image, on les touche à peine |
| Haut | `layer3`, `layer4`, `fc` | **1e-4** | formes complexes propres à ImageNet : à adapter aux IRM |

   Variante plus simple pour un premier essai : un seul lr de 1e-4 pour tout.

   **Pourquoi deux groupes** (*discriminative learning rates*) : un réseau pré-entraîné va du général au spécifique. Les couches basses (bords, contrastes, textures) valent pour toute image : déjà bonnes, un petit lr les ajuste à peine. Les couches hautes (yeux, roues, pattes d'ImageNet) doivent se réorganiser pour les tumeurs : lr 10 fois plus fort. La tête est propre à la tâche : groupe rapide.
   - lr fort partout : les filtres bas sont abîmés dès les premières epochs par des gradients encore bruités, on perd le bénéfice du pré-entraînement ;
   - lr faible partout : les couches hautes s'adaptent trop lentement, 25 epochs ne suffisent pas.

   Gain typique sur un petit dataset : réel mais modeste (de l'ordre d'un point de F1). À mesurer : lancer les deux versions (un lr / deux groupes) et comparer dans `resultats.csv`.
4. **Crée un nouveau scheduler** cosinus sur ce nouvel optimiseur.
5. **Entraîne 25 epochs**, patience 8 (la val est bruitée au début, voir le journal).
6. Sauve `resnet18_ft.pt` et note le run `resnet18_ft`.

⚠️ lr de 1e-4 et non 1e-3 : un lr trop fort sur des poids pré-entraînés détruit ce qu'ils savaient dès les premières epochs.

---

### Tâche 5 : comparer avec la baseline

**Outils**
- `ConfusionMatrixDisplay.from_predictions(..., normalize=None)` puis `normalize="true"`
- `classification_report(..., target_names=CLASSES, digits=3)`
- `pd.read_csv(RESULTATS_CSV)` : tableau des runs
- `plt.subplots(1, 2)` : courbes des deux phases

**Consigne**

1. Matrice de confusion sur val : combien de meningioma → pituitary et de tumeurs → `notumor`, contre 10 et 5 pour la baseline ?
2. Courbes loss et F1 de la phase 2 : surapprentissage ou non ?
3. Tableau `resultats.csv` : baseline, phase 1, phase 2 côte à côte.
4. Note les résultats et la décision dans le journal.

✅ Gain net de macro-F1 par rapport à la baseline. Sinon, chercher un bug avant de chercher un meilleur réglage : mode `"imagenet"` oublié, réseau resté gelé en phase 2, ancien optimiseur réutilisé.

### Tâche 6 (si le temps le permet) : efficientnet_b0

**Outils**
- `models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)`
- La tête est `model.classifier[1]` (`Linear(1280, 1000)`), pas `model.fc`

**Consigne**

Même démarche que resnet18 (phases 1 et 2), puis compare les trois modèles. Le meilleur passe à l'étape 6.

---

## Étape 6 · Optimisation

Une modification à la fois, sur le meilleur modèle de l'étape 5 :

- taille d'entrée (224 / 256 / 320)
- force de l'augmentation
- dropout avant la dernière couche
- label smoothing (`CrossEntropyLoss(label_smoothing=0.1)`)
- rééquilibrage par `WeightedRandomSampler` au lieu de la loss pondérée

Optionnel : recherche automatique avec Optuna sur lr, weight decay et dropout.

✅ Tableau d'ablation dans `resultats.csv`. Les petits écarts sont confirmés sur 2 ou 3 graines.

---

## Étape 7 · Interprétabilité et fiabilité

À faire **avant l'étape 6** : `notumor` est à 1,000 sur la val avec resnet18_ft, et le biais de source est connu. Avant d'optimiser un modèle, vérifier qu'il regarde la bonne chose.

**Modèle** : `resnet18_ft.pt`, en `model.eval()`, loaders en `mode="imagenet"`. Tout se fait sur la **validation** (le test reste fermé jusqu'à l'étape 8). CPU suffisant.

### Tâche 1 : les erreurs, une par une

**Outils**
- `np.where(y_true != y_pred)[0]` : indices des erreurs (même ordre que `val.csv`, le val loader n'est pas mélangé)
- `pd.read_csv(PROCESSED_DIR / "val.csv")["chemin_224"]` + `Image.open(absolu(...))` : l'image prétraitée, sans dé-normalisation
- `torch.softmax(logits, dim=1)` : probabilités ; `.max(dim=1)` donne la confiance et la classe prédite
- `plt.subplots(2, 4)` pour les 8 erreurs

**Consigne**

Affiche les 8 erreurs avec en titre `vrai → prédit (confiance %)`. Pour chacune : cas ambigu (coupe inhabituelle, petite tumeur, image floue) ou erreur nette ? Une erreur à plus de 95 % de confiance peut être une **étiquette fausse** dans le dataset : à noter.

---

### Tâche 2 : Grad-CAM, où le modèle regarde-t-il ?

**Principe** : on prend les cartes d'activation de la dernière couche convolutive (`layer4`, 512 cartes de 7 × 7), on les pondère par le gradient du score de la classe, on les additionne et on agrandit le résultat à 224 × 224. Les zones chaudes sont celles qui ont fait monter le score.

**Outils**
- `pip install grad-cam`
- `from pytorch_grad_cam import GradCAM`
- `from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget`
- `from pytorch_grad_cam.utils.image import show_cam_on_image`
- `GradCAM(model=model, target_layers=[model.layer4[-1]])` : la couche cible
- `cam(input_tensor=x, targets=[ClassifierOutputTarget(k)])` : carte `(B, 224, 224)` entre 0 et 1, pour la classe `k`
- `show_cam_on_image(img_rgb_0_1, carte, use_rgb=True)` : superpose ; l'image doit être un tableau `float32` `(224, 224, 3)` entre 0 et 1 (le gris répété 3 fois)
- Alternative sans librairie : `register_forward_hook` et `register_full_backward_hook` sur `model.layer4`

**Consigne**

Grille de 16 images de val, 4 par classe, bien classées, avec l'IRM et la carte côte à côte (cible = classe prédite). Puis les 8 erreurs, avec deux cartes chacune : vraie classe et classe prédite.

Critères :
- ✅ **tumeurs** : la carte est sur la tumeur, pas sur le crâne, un texte ou une bordure ;
- ✅ **`notumor`** : la carte est répartie sur le cerveau, pas sur les bords de l'image, les bandes noires de padding ou les règles graduées incrustées. Si elle est sur les bords, c'est le biais de source : le noter et le traiter avant l'étape 6.

---

### Tâche 3 : calibration, le modèle est-il trop sûr de lui ?

**Principe** : un modèle bien calibré qui annonce 90 % de confiance a raison 90 % du temps. Les réseaux fine-tunés sont souvent **trop confiants**.

**Outils**
- `torch.softmax(logits, dim=1).max(dim=1)` : confiance et prédiction
- `from sklearn.calibration import calibration_curve` ou à la main avec `np.digitize(confiance, np.linspace(0, 1, 11))` : 10 tranches
- **ECE** (*expected calibration error*) : $\text{ECE} = \sum_b \frac{n_b}{N} \lvert \text{acc}_b - \text{conf}_b \rvert$, moyenne pondérée des écarts par tranche
- **Temperature scaling** : `T = nn.Parameter(torch.ones(1))`, logits divisés par `T`, `T` optimisé sur la val avec `torch.optim.LBFGS([T], lr=0.01, max_iter=50)` pour minimiser la `CrossEntropyLoss`

**Consigne**

1. Diagramme de fiabilité : confiance moyenne (x) contre accuracy (y) par tranche, avec la diagonale idéale.
2. ECE avant et après temperature scaling. Note la valeur de `T` trouvée (`T > 1` : le modèle était trop sûr de lui).
3. Le temperature scaling ne change **aucune prédiction** (même argmax), seulement les confiances : vérifie que l'accuracy est identique.

---

### Tâche 4 : seuil de doute, « avis humain requis »

**Outils**
- Les confiances calibrées de la tâche 3
- Une boucle sur des seuils `np.linspace(0.5, 0.99, 50)`
- Pour chaque seuil : **couverture** = part des cas où le modèle répond, **accuracy sur les cas couverts**

**Consigne**

Trace accuracy couverte et couverture en fonction du seuil. Choisis un seuil sur la val (par exemple le plus bas qui donne 100 % sur les cas couverts, ou 99,5 %). Note combien de cas sont renvoyés à un humain et lesquels des 8 erreurs en font partie.

---

### Tâche 5 : synthèse dans le journal

**Consigne**

Une ligne de journal : ce que montre le Grad-CAM (biais de source confirmé ou non), ECE avant / après et `T`, seuil choisi, couverture et accuracy couverte. Les figures les plus parlantes (grille Grad-CAM, diagramme de fiabilité, courbe du seuil) vont dans `reports/figures/` pour le site.

---

## Étape 8 · Évaluation finale (une seule fois) ✅ terminée

Sur `test.csv`, avec le modèle et les réglages figés :

- accuracy, macro-F1, matrice de confusion 4 × 4
- précision, rappel et F1 par classe
- en binaire « tumeur / pas de tumeur » :

$$\text{sensibilité} = \frac{VP}{VP + FN} \qquad \text{spécificité} = \frac{VN}{VN + FP}$$

- $VP$ : IRM avec tumeur classées « tumeur » (quel que soit le type)
- $FN$ : IRM avec tumeur classées « pas de tumeur », l'erreur la plus grave
- $VN$, $FP$ : IRM sans tumeur classées « pas de tumeur », et classées « tumeur » à tort

✅ Résultats reportés tels quels dans la fiche modèle, même s'ils sont en dessous de la validation.

---

### Résultat et limite documentée

| Métrique (test, 1 384 images) | Valeur | Validation (656 images) |
|---|---|---|
| Accuracy | 0,930 | 0,988 |
| Macro-F1 | **0,923** | 0,988 |
| Rappel glioma · meningioma · notumor · pituitary | 0,858 · 0,890 · 1,000 · 0,998 | 0,995 · 0,974 · 1,000 · 0,990 |
| Sensibilité tumeur | **0,938** (72 tumeurs manquées sur 1 161) | 0,998 (1 sur 597) |
| Spécificité | 1,000 (223 / 223) | 1,000 |
| Précision `notumor` | 0,756 | 0,983 |
| IC 95 % (bootstrap, 1 000 tirages) | accuracy [0,916 ; 0,942] · macro-F1 [0,908 ; 0,937] · sensibilité [0,924 ; 0,951] | |
| ECE (T = 1,245) | **0,044** | 0,003 |
| Seuil 0,94 : cas renvoyés à un humain | 126 (9,1 %) | 33 (5,0 %) |
| Seuil 0,94 : accuracy sur les cas couverts | 0,966 | 0,998 |
| Seuil 0,94 : erreurs interceptées | 54 / 97 | 7 / 8 |
| Seuil 0,94 : tumeurs manquées interceptées | **38 / 72** | 1 / 1 |

**Décision : on documente la limite, on ne corrige pas.** Le modèle livré est resnet18_ft tel quel ; ces chiffres sont son résultat officiel.

**La limite**, à reprendre telle quelle dans la fiche modèle, le README et le site :
- presque toute la chute val → test vient d'une seule confusion : **tumeur → `notumor`** (42 gliomas, 30 meningiomas) ;
- le modèle ne rate aucun cerveau sain (spécificité 1,000), mais **classe 6,2 % des tumeurs du test comme saines**, l'erreur la plus grave en contexte médical ;
- la validation, tirée du même dossier `Training` que l'entraînement, ne l'a pas détecté : elle partage les caractéristiques du train. Le dossier `Testing` d'origine ne suit pas la même distribution ;
- cause probable : le **biais de source** identifié à l'étape 1 (`notumor` vient d'une autre source, images plus petites et d'un autre rendu) : le modèle a en partie appris à reconnaître la source plutôt que l'absence de tumeur. Hypothèse cohérente avec l'étape 1 (un arbre de décision sur la seule taille d'origine prédit `notumor` à 0,944), **non vérifiée** sur les 72 cas (tailles d'origine, Grad-CAM) ;
- **le modèle se trompe avec assurance** : ECE de 0,044 sur le test contre 0,003 en val, et **34 des 72 tumeurs manquées ont une confiance ≥ 94 %**. Le seuil de doute en intercepte 38, mais il reste 34 tumeurs classées saines sans alerte (2,9 % des tumeurs du test). La calibration et le seuil, réglés sur une val de même distribution que le train, ne protègent pas contre un changement de source ;
- leçon : un score de validation très élevé sur une classe connue pour être biaisée est un signal d'alerte, pas une réussite. Une validation tirée du même dossier que le train ne mesure pas la généralisation à une autre source.

**Pistes pour une v2** (non faites ; le test ayant été vu, une v2 devrait le déclarer ou être évaluée sur une autre source) : vérifier le raccourci (tailles d'origine et Grad-CAM des 72 cas), validation construite par source, homogénéisation plus forte des images entre sources, données `notumor` d'une autre provenance.

---

## Étape 9 · Livraison ✅ terminée

1. `reports/fiche_modele.md` : données et nettoyage, modèle, entraînement, résultats test, Grad-CAM, limites (**tumeur → `notumor` sur le test, voir étape 8**, données Kaggle d'origine incertaine, biais de source de `notumor`, 65,9 % de `notumor` retirées comme variantes, pas d'identifiant patient, coupes 2D uniquement, **pas un dispositif médical**)
2. Export ONNX + vérification de parité (comme MNIST)
3. **PRJ-03 sur le portfolio** : dépôt d'une image au lieu du dessin, prédiction + barres + mention « avis humain requis » sous le seuil. Grad-CAM côté navigateur en option : sinon, une galerie de cartes précalculées.
4. README du dépôt avec les résultats et une figure Grad-CAM

---

## Journal des décisions

| Date | Décision | Raison |
|---|---|---|
| 09/12/2026 | Toutes les images converties en niveaux de gris (`convert("L")`) à l'ouverture. Le dataset mélange les modes `L`, `RGB` et `P` (palette). | Les IRM sont en noir et blanc : le RGB n'apporte aucune information, il triple seulement la taille des données. `convert` applique aussi la palette des images `P`, ce qui donne les vraies intensités. Pour les modèles pré-entraînés (étape 5), le canal gris sera répété 3 fois à l'entrée. |
| 09/12/2026 | Taille d'entrée : 224 × 224. Les tailles 320, 384 et 512 seront testées comme variable à l'étape 6. Avant le redimensionnement : recadrage des bordures noires, puis padding en carré (pas de déformation). 78 % des images sont déjà carrées, les 22 % restantes sont complétées en carré avec du noir. Images redimensionnées une seule fois et sauvées dans `data/processed/images_224/`. | 224 est la taille d'entraînement des modèles pré-entraînés sur ImageNet (étape 5). En 512, chaque epoch serait environ 5 fois plus lente et la mémoire de la GTX 1060 (6 Go) limiterait le batch à 8 ou 16 : on garde la vitesse d'itération pour les étapes 4 à 6, et on n'augmente la taille que si elle améliore nettement la macro-F1. |
| 09/12/2026 | Doublons exacts (hash md5) : aucun entre Training et Testing, aucun rangé dans deux classes. Les 187 copies en trop sont marquées `doublon` : une seule image gardée par groupe de copies, dans chaque jeu. Le découpage train / validation se fait **après** cette suppression. Quasi-doublons (hash perceptuel) à vérifier ensuite. | Une image présente plusieurs fois pèse plus que les autres dans l'entraînement (sur-apprentissage de ces cas). Surtout, si ses copies tombaient à la fois dans le train et dans la validation, le modèle serait évalué sur des images qu'il a déjà vues : la validation serait trop optimiste et fausserait tous les choix. |
| 09/12/2026 | **Biais de source confirmé** : taille médiane 512 × 512 pour les 3 classes de tumeurs, 230 × 244 pour `notumor`. Mesures prises : (1) recadrage + padding + redimensionnement identiques pour toutes les classes ; (2) augmentation de résolution sur le train (réduction puis ré-agrandissement aléatoire, léger flou) pour rendre la netteté non informative ; (3) sonde de raccourci : mesurer à quel point la taille d'origine seule prédit la classe ; (4) Grad-CAM sur les `notumor` à l'étape 7. Limite à reporter dans la fiche modèle. | La classe `notumor` vient d'une autre source que les tumeurs. Le modèle peut apprendre à reconnaître la source (taille, netteté, bandes de padding, contraste) au lieu de l'absence de tumeur, et obtenir un excellent score sans valeur médicale. |
| 09/12/2026 | **Quasi-doublons** : phash (distance ≤ 4) puis corrélation des images 64 × 64 (≥ 0,98 dans un même jeu, ≥ 0,95 entre Training et Testing). Paires regroupées en composantes connexes. Une seule image gardée par groupe ; si le groupe touche le test, on garde une image du test et on retire toutes celles du train. **1 441 images retirées au total**, copies exactes comprises (les 187 copies exactes ont aussi une distance phash de 0 et une corrélation de 1), dont **1 187 `notumor` (65,9 % de la classe)**. | Inspection visuelle : les groupes sont des variantes augmentées d'une même IRM (luminosité, contraste, netteté, recadrage), certaines à cheval sur Training et Testing (fuite). La source de `notumor` était massivement pré-augmentée : garder ces variantes ferait compter jusqu'à 28 fois la même IRM et fausserait le test. Conséquence : déséquilibre des classes, à traiter à l'étape 4. Les scores publiés sur ce dataset sans ce nettoyage sont probablement optimistes. Contrôle : 6 groupes `notumor` tirés au hasard, tous composés de variantes d'une même IRM. |
| 09/12/2026 | **Découpage final** (validation = 15 % du Training nettoyé, stratifiée, graine 0). Train 3 717 (glioma 1 173, meningioma 1 084, notumor 331, pituitary 1 129) · Val 656 (207 / 191 / 59 / 199) · Test 1 384 (379 / 382 / 223 / 400). Aucun hash commun entre les trois jeux. Poids de classe pour la loss : $w_k = N / (K \cdot n_k)$ → 0,79 / 0,86 / 2,81 / 0,82. | `notumor` ne représente plus que 8,9 % du train contre 16,1 % du test : l'accuracy de test n'est pas comparable à celle de validation, d'où la macro-F1 comme métrique principale. Avec 59 `notumor` en validation, une image vaut 1,7 point de rappel : les écarts de rappel `notumor` inférieurs à ~5 points entre deux runs ne sont pas significatifs. |
| 09/12/2026 | **Labels contradictoires** : les groupes de quasi-doublons mélangeant plusieurs classes sont retirés en entier. Effet : 2 gliomes en moins dans le test (1 386 → 1 384), train et validation inchangés, poids de classe inchangés. Correction de la trace : les 187 copies exactes sont désormais marquées `doublon` (le filtre `isin` sur un masque booléen ne marquait rien). | Une même IRM rangée dans deux classes est une erreur d'étiquette : en garder une copie, c'est garder une étiquette peut-être fausse, et dans le test, c'est mesurer le modèle contre une réponse douteuse. |
| 10/12/2026 | **Pipeline de données** (`src/donnees.py`) : images prétraitées une fois dans `data/processed/images_224/<hash>.png` (colonne `chemin_224` des manifestes). Normalisation du mode gris : **μ = 0,1943, σ = 0,1810** (train prétraité, sans augmentation). Batch 32, 2 workers. | μ et σ bas : les IRM sont majoritairement noires, même après recadrage. Les valeurs sont calculées une fois et réutilisées partout (val, test, démo web). |
| 10/12/2026 | **Entraînement sur Kaggle** (GPU T4, Internet activé) : le portable n'a pas de GPU NVIDIA. Code `src/` uploadé en dataset privé `brain-tumor-mri-deep-learning` et copié dans `/kaggle/working` ; dataset brut relié par lien symbolique `data/raw/brain-tumor-mri-dataset` (pas de copie). Notebooks rendus portables (cellule de setup sans effet en local, `autoreload` optionnel). Les trois notebooks sont exécutés dans un seul notebook Kaggle (`kaggle_complet.ipynb`). | Chaque notebook Kaggle a son propre `/kaggle/working` : analyse, pipeline et entraînement doivent tourner dans la même session pour partager manifestes et images prétraitées. Les chemins relatifs des manifestes fonctionnent tels quels grâce au lien. |
| 10/12/2026 | **Baseline** : `CNN(p_dropout=0.5, use_bn=True)`, 5 blocs conv 32-64-128-256-256, GAP, AdamW (lr 1e-3, weight decay 0,01), cosinus, loss pondérée, batch 32, graine 0. 30 epochs : macro-F1 0,937. **50 epochs : macro-F1 val 0,950**, accuracy 95,3 %, meilleure epoch 49 (val loss 0,134). Rappels : glioma 0,957 · meningioma 0,916 · notumor 0,966 · pituitary 0,980. Run de 50 epochs retenu comme référence. | À 30 epochs, la val loss baissait encore à la fin. À 50, plateau dès l'epoch 40 (F1 0,943 à 0,950) avec train loss (0,12) ≈ val loss (0,13) : pas de surapprentissage, mais ce CNN a atteint sa limite ; plus d'epochs n'apporteraient rien. Val instable jusqu'à l'epoch 30 environ (pics de val loss jusqu'à 2,0, F1 jusqu'à 0,37) : LR élevé + statistiques BatchNorm en retard + petite val ; stabilisé quand le cosinus fait baisser le LR. Conséquence : patience d'early stopping à garder ≥ 8. Écarts de moins de ~0,5 point d'accuracy = 3 images = bruit. `notumor` à surveiller au Grad-CAM (biais de source). Leviers suivants : transfer learning, puis résolution. |
| 10/12/2026 | **Matrice de confusion de la baseline (val, 656 images, 31 erreurs)**. Confusions principales : meningioma → pituitary **10**, glioma → meningioma **8**, meningioma → notumor **4**, pituitary → meningioma 3. Tumeurs prédites `notumor` (faux négatifs) : **5 sur 597** (4 meningiomas, 1 pituitary). `notumor` prédit tumeur : 2 sur 59. Précisions : glioma 0,990 · meningioma 0,936 · notumor 0,919 · pituitary 0,942. | Meningioma est la classe à travailler : elle part surtout vers pituitary (méningiomes parasellaires proches de la selle turcique, comme les adénomes hypophysaires) et fournit 4 des 5 tumeurs manquées, l'erreur la plus grave en contexte médical. Objectif du transfer learning : réduire meningioma → pituitary et les faux négatifs `notumor`. À inspecter : grille des images mal classées. |
| 11/12/2026 | **Transfer learning resnet18** (ImageNet, entrée gris répété en 3 canaux, normalisation ImageNet). **Phase 1** (tout gelé sauf `fc`, 2 052 paramètres, AdamW lr 1e-3, 8 epochs) : macro-F1 val 0,832, accuracy 83,2 %, val loss 0,399 (rappels 0,889 / 0,660 / 1,000 / 0,889). **Phase 2** (tout dégelé, AdamW wd 0,01, deux groupes : lr 1e-5 pour `conv1`-`layer2`, 1e-4 pour `layer3`-`fc`, cosinus 25 epochs, patience 8) : arrêt à l'epoch 22, meilleure epoch 14. **Macro-F1 val 0,988**, accuracy 98,8 %, val loss 0,041. Rappels : glioma 0,995 · meningioma 0,974 · notumor 1,000 · pituitary 0,990. Environ 18 s par epoch sur T4. **resnet18_ft devient le modèle de référence.** | Phase 1 sous la baseline comme attendu : filtres ImageNet non adaptés, meningioma s'effondre (0,660), mais `notumor` déjà à 1,000 avec des filtres gelés, ce qui va dans le sens du biais de source (netteté, texture). Phase 2 : +3,8 points de macro-F1 sur la baseline, 8 erreurs sur 656 au lieu de 31 ; meningioma passe de 0,916 à 0,974. Train loss 0,006 contre val loss 0,041 : le modèle mémorise le train, l'early stopping a retenu l'epoch 14 avant que la val ne se dégrade. `notumor` à 1,000 : excellent ou raccourci, à trancher au Grad-CAM (étape 7). Comparaison un lr / deux groupes non faite. |
| 11/12/2026 | **Matrice de confusion resnet18_ft (val, 8 erreurs sur 656)**. Meningioma → pituitary **3** (baseline : 10), meningioma → glioma 2, glioma → meningioma **1** (baseline : 8), pituitary → meningioma 1, pituitary → notumor 1. Tumeurs prédites `notumor` : **1 sur 597** (baseline : 5). `notumor` prédit tumeur : 0 sur 59. | Toutes les confusions de la baseline reculent fortement. Il reste une seule tumeur manquée (un pituitary). Les erreurs restantes sont surtout meningioma ↔ autres tumeurs (6 sur 8), donc entre tumeurs, pas tumeur ↔ sain : l'erreur la plus grave en contexte médical est devenue rare. À inspecter : les 8 images. |
| 11/12/2026 | **Seuil de doute (resnet18_ft, val, confiance calibrée)** : **0,94**. 33 cas sur 656 renvoyés à un humain (5,0 %), accuracy 99,84 % sur les 623 cas où le modèle répond, **7 erreurs sur 8 interceptées**. Aucun seuil ne donne 100 % : une erreur reste à plus de 99 % de confiance. | 0,94 est le point où l'accuracy couverte atteint son maximum ; au-delà, la couverture chute (88 % à 0,99) sans rien gagner. L'erreur restante, très confiante, est candidate à une étiquette fausse dans le dataset : à vérifier visuellement. Seuil choisi sur la val et mesuré sur la val : chiffres optimistes, à confirmer sur le test (étape 8). |
| 11/12/2026 | **Calibration (resnet18_ft, val)** : temperature scaling, **T = 1,245**. NLL 0,0459 → 0,0434, **ECE 0,0035 → 0,0030**. Prédictions inchangées. 635 images sur 656 dans la tranche de confiance 90-100 %. `T_VAL = 1.245` et `SEUIL = 0.94` figés pour l'étape 8. | Le modèle était déjà très bien calibré : T > 1 confirme une légère surconfiance, mais l'ECE de départ est déjà quasi nulle et le gain est marginal. Le diagramme est peu informatif : presque tout est dans la dernière tranche, et les autres tranches (3 à 14 images) sont trop petites pour être interprétées. On garde T pour la cohérence du seuil (choisi sur les confiances calibrées). |
| 11/12/2026 | **Évaluation finale sur le test (resnet18_ft, 1 384 images)** : **accuracy 0,930, macro-F1 0,923** (val : 0,988), 97 erreurs. Rappels : glioma 0,858 · meningioma 0,890 · notumor 1,000 · pituitary 0,998. Précision notumor 0,756. **72 tumeurs prédites `notumor`** (42 gliomas, 30 meningiomas) : sensibilité tumeur 0,938 (1 089 / 1 161), spécificité 1,000 (223 / 223). En val : 1 seule tumeur manquée sur 597. | Chute de 6,5 points entre val et test, concentrée sur une seule confusion : tumeur → `notumor`. La val (tirée du dossier Training) ne l'a pas vue venir : le dossier Testing d'origine ne suit pas la même distribution. Hypothèse principale : le raccourci de source identifié à l'étape 1 (le modèle reconnaît des caractéristiques de l'image propres à la source de `notumor`, pas l'absence de tumeur) ; les gliomas et meningiomas du test qui partagent ces caractéristiques sont classés `notumor`. À vérifier sans toucher au modèle : tailles d'origine et Grad-CAM des 72 cas. Chiffres reportés tels quels : c'est le résultat officiel de resnet18_ft. |
| 11/12/2026 | **Test, suite (cellules 3 à 5)** : IC 95 % accuracy [0,916 ; 0,942], macro-F1 [0,908 ; 0,937], sensibilité [0,924 ; 0,951]. ECE test 0,044 (val 0,003). Seuil 0,94 : 126 cas renvoyés (9,1 %), accuracy couverte 0,966, 54 erreurs sur 97 interceptées, **38 tumeurs manquées sur 72 interceptées**. | Sur le test, le modèle est mal calibré et se trompe avec assurance : 34 tumeurs classées saines à ≥ 94 % de confiance échappent au seuil. La calibration et le seuil ne valent que sur des données de même distribution que celles où ils ont été réglés. Ajouté à la limite documentée (étape 8). |
| 11/12/2026 | **Décision : documenter la limite, pas de v2.** resnet18_ft est le modèle livré, avec ses résultats de test. | Corriger après avoir vu le test reviendrait à régler le modèle sur le test. La limite est mieux mise en valeur documentée qu'escamotée : c'est elle qui montre la méthode (biais repéré à l'étape 1, confirmé au test). |
| 11/12/2026 | **Correction des chiffres de la phase 1** : le modèle sauvegardé `resNet18_8ep_phase1.pt`, réévalué sur la val, donne macro-F1 0,832, accuracy 83,2 %, val loss 0,399, rappels 0,889 / 0,660 / 1,000 / 0,889 (meilleure epoch 8), identiques au journal d'entraînement du notebook. Les valeurs notées auparavant (0,829, 82,9 %, rappels 0,884 / 0,654 / 0,983 / 0,894) ne correspondaient pas à ce modèle. `reports/resultats.csv` corrigé (la ligne phase 1 portait la val loss et l'accuracy du CNN, et 15 epochs au lieu de 8) et complété par la ligne resnet18_ft. | Le fine-tuning repart de ce fichier : ce sont ses chiffres qui comptent. Conclusions inchangées (phase 1 sous la baseline, meningioma effondré, `notumor` déjà parfait avec des filtres gelés). |
| 11/12/2026 | **Livraison (étape 9)** : resnet18_ft exporté en ONNX **fp16 (22,4 Mo)**, sorties logits et cartes de `layer4` pour la CAM dans le navigateur. Int8 statique QDQ écarté (96,6 % de classes identiques à PyTorch, macro-F1 à 0,021 du résultat officiel). fp16 sur le test : même classe que PyTorch pour 100 % des 1 384 images, écart moyen des probabilités 9,6e-5, sensibilité, spécificité et macro-F1 identiques. Parité navigateur : 22 / 22 images de référence OK (gris et Lanczos identiques à Pillow, CAM corrélée à 1,000). PRJ-03 publié sur le portfolio (8 intercalaires, démo avec galerie de 12 images du test dont 3 cas d'échec), fiche modèle et README à jour. Dataset sous licence CC BY 4.0, attribution affichée. | fp16 est la plus petite version qui respecte tous les critères de parité ; le modèle n'est téléchargé qu'à l'ouverture de la démo, et aucune image ne quitte le navigateur. |

## Résultats

| Run | Modèle | Réglages | Val macro-F1 | Val acc | Rappel min | Notes |
|---|---|---|---|---|---|---|
| baseline_cnn_50ep | CNN 5 blocs (from scratch) | AdamW 1e-3, wd 0,01, cosinus, 50 epochs, dropout 0,5, BN, loss pondérée, 224 gris | **0,950** | 95,3 % | 0,916 (meningioma) | meilleure epoch 49 ; 30 epochs : F1 0,937 |
| resnet18_phase1 | resnet18 ImageNet, gelé (tête seule) | AdamW 1e-3 sur fc, 8 epochs, loss pondérée, 224 imagenet | 0,832 | 83,2 % | 0,660 (meningioma) | 2 052 paramètres entraînables ; meilleure epoch 8 |
| resnet18_ft | resnet18 ImageNet, fine-tuning complet | AdamW wd 0,01, lr 1e-5 (conv1-layer2) / 1e-4 (layer3-fc), cosinus 25 ep, patience 8 | **0,988** | 98,8 % | 0,974 (meningioma) | meilleure epoch 14, arrêt à 22 ; ≈ 18 s/epoch |
| **resnet18_ft · TEST** | modèle livré | T = 1,245, seuil 0,94 | **0,923** | 93,0 % | 0,858 (glioma) | évaluation finale unique ; 72 tumeurs → notumor ; sensibilité 0,938 |

### Architectures

**`baseline_cnn_50ep`** : CNN de zéro, entrée 1 × 224 × 224 (gris), **979 684 paramètres**.

| Couche | Réglages | Sortie |
|---|---|---|
| Bloc 1 | Conv2d 1 → 32, noyau 3, padding 1, sans biais · BatchNorm · ReLU · MaxPool 2 | 32 × 112 × 112 |
| Bloc 2 | Conv2d 32 → 64, noyau 3, padding 1, sans biais · BatchNorm · ReLU · MaxPool 2 | 64 × 56 × 56 |
| Bloc 3 | Conv2d 64 → 128, noyau 3, padding 1, sans biais · BatchNorm · ReLU · MaxPool 2 | 128 × 28 × 28 |
| Bloc 4 | Conv2d 128 → 256, noyau 3, padding 1, sans biais · BatchNorm · ReLU · MaxPool 2 | 256 × 14 × 14 |
| Bloc 5 | Conv2d 256 → 256, noyau 3, padding 1, sans biais · BatchNorm · ReLU · MaxPool 2 | 256 × 7 × 7 |
| GAP | AdaptiveAvgPool2d(1) + Flatten | 256 |
| Tête | Dropout 0,5 · Linear 256 → 4 | 4 logits |

Champ réceptif final : 94 × 94 pixels (≈ 42 % de l'image). Pas de biais dans les convolutions : la BatchNorm qui suit le rend inutile.

| Entraînement | Valeur |
|---|---|
| Optimiseur | AdamW, lr 1e-3, weight decay 0,01 |
| Scheduler | CosineAnnealingLR, T_max = 50 |
| Loss | CrossEntropy pondérée (0,79 / 0,86 / 2,81 / 0,82) |
| Batch · epochs · patience | 32 · 50 · 5 |
| Augmentation (train) | dégradation de résolution aléatoire · rotation ±10°, translation ±5 %, zoom 0,9 à 1,1 · luminosité et contraste ±10 % · flip horizontal |
| Normalisation | μ = 0,1943, σ = 0,1810 (1 canal) |
| Matériel | Kaggle, GPU T4, ≈ 9,2 s par epoch |
