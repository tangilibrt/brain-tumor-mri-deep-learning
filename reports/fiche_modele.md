# Fiche modèle : classification d'IRM de tumeurs cérébrales (resnet18_ft)

**Ce modèle n'est pas un dispositif médical.** Projet pédagogique de deep learning, sans validation clinique.

## 1. Usage prévu et non prévu

**Usage prévu**
- Démonstration pédagogique : classer une coupe IRM cérébrale 2D en 4 classes (`glioma`, `meningioma`, `notumor`, `pituitary`).
- Illustration d'une méthode : nettoyage de données, transfer learning, calibration, seuil de doute, et documentation honnête d'une limite.

**Usage non prévu**
- Tout usage clinique, diagnostic, dépistage ou aide à la décision sur des patients.
- Images d'une autre source, d'un autre appareil ou d'un autre format que le jeu d'entraînement : le modèle n'a vu que des coupes 2D de ce jeu et échoue sur d'autres sources.
- Volumes 3D, séquences multiples, ou toute classe hors des quatre prévues.

## 2. Données et nettoyage

- **Source** : Kaggle, `masoudnickparvar/brain-tumor-mri-dataset`, coupes IRM 2D en 4 classes. Licence : CC BY 4.0 (Masoud Nickparvar). Le dataset agrège figshare, SARTAJ et Br35H ; les images de la démo sont recadrées et redimensionnées (224 x 224, gris).
- **Modes d'image** mélangés (`L`, `RGB`, `P`), tous convertis en niveaux de gris. 78 % des images sont carrées.
- **Doublons exacts** (md5) : 187 copies retirées. Aucun doublon exact entre Training et Testing ni entre classes.
- **Quasi-doublons** : hash perceptuel (distance de Hamming ≤ 4), confirmés par corrélation d'images 64 × 64 (≥ 0,98 dans un même jeu, ≥ 0,95 entre Training et Testing). Groupes connexes ; groupes à classes contradictoires retirés en entier (2 gliomes en moins dans le test) ; si un groupe touche le test, on garde une image du test et on retire celles du train.
- **Total retiré** : 1 441 images (copies exactes comprises), dont 1 187 `notumor` (65,9 % de la classe). Chaque image écartée garde sa raison dans l'inventaire ; aucun fichier brut n'est supprimé.
- **Découpage** : validation = 15 % du Training nettoyé, stratifiée, graine 0. Aucun hash commun entre les trois jeux.

| Jeu | glioma | meningioma | notumor | pituitary | Total |
|---|---|---|---|---|---|
| Train | 1 173 | 1 084 | 331 | 1 129 | 3 717 |
| Validation | 207 | 191 | 59 | 199 | 656 |
| Test | 379 | 382 | 223 | 400 | 1 384 |

- **Biais de source** : taille médiane 512 × 512 pour les trois classes de tumeurs, 230 × 244 pour `notumor`. Un arbre de décision sur la seule taille d'origine prédit `notumor` à 0,944.
- **Prétraitement** (une fois, sauvé en PNG 224 × 224) : conversion en gris, recadrage des bordures noires, padding carré noir centré, redimensionnement 224 × 224.
- **Augmentations** (train) : rotation ±10°, translation ±5 %, zoom 0,9 à 1,1, luminosité et contraste ±10 %, symétrie horizontale, dégradation aléatoire de la résolution (taille entre 112 et 224 puis retour à 224) et léger flou, contre le biais de source.

## 3. Modèle

- **resnet18** pré-entraîné sur ImageNet, canal gris répété 3 fois en entrée, normalisation ImageNet (μ = 0,485 / 0,456 / 0,406, σ = 0,229 / 0,224 / 0,225).
- Dernière couche remplacée par `Linear(512, 4)`. Environ 11,2 millions de paramètres au total.
- **Référence (baseline)** : CNN de zéro, 5 blocs conv 32-64-128-256-256 (BatchNorm, ReLU, MaxPool), GAP, dropout 0,5, `Linear(256, 4)`, 979 684 paramètres, entrée 1 × 224 × 224.
- Export ONNX pour la démo web : taille du modèle publié : 22,4 Mo (fp16 ; même classe que PyTorch sur 100 % du test, écart moyen des probabilités 9,6e-5).

## 4. Entraînement

- Kaggle, GPU T4. Loss pondérée (0,79 / 0,86 / 2,81 / 0,82), AdamW avec weight decay 0,01, batch 32, graine fixée.
- **Phase 1** : tout gelé sauf la tête (2 052 paramètres), lr 1e-3, 8 epochs.
- **Phase 2** : tout dégelé, deux groupes de lr (1e-5 pour `conv1`, `bn1`, `layer1`, `layer2` ; 1e-4 pour `layer3`, `layer4`, `fc`), cosinus sur 25 epochs, patience 8. Arrêt à l'epoch 22, meilleure epoch 14, environ 18 s par epoch.

| Run | Macro-F1 val | Accuracy val | Rappel le plus faible |
|---|---|---|---|
| Baseline CNN (50 epochs) | 0,950 | 95,3 % | 0,916 (meningioma) |
| resnet18 phase 1 | 0,832 | 83,2 % | 0,660 (meningioma) |
| resnet18 fine-tuning (phase 2) | 0,988 | 98,8 % | 0,974 (meningioma) |

En validation, le fine-tuning fait 8 erreurs sur 656 contre 31 pour la baseline.

## 5. Résultats sur le test (évaluation unique, 1 384 images)

| Métrique | Test | IC 95 % (bootstrap, 1 000 tirages) | Validation |
|---|---|---|---|
| Accuracy | 0,930 | [0,916 ; 0,942] | 0,988 |
| Macro-F1 | 0,923 | [0,908 ; 0,937] | 0,988 |
| Sensibilité (tumeur) | 0,938 | [0,924 ; 0,951] | 0,998 |
| Spécificité | 1,000 | [1,000 ; 1,000] | 1,000 |

Binaire « tumeur / pas de tumeur » : VP 1 089, FN 72, VN 223, FP 0.

**Par classe (test)**

| Classe | Précision | Rappel | F1 | Effectif |
|---|---|---|---|---|
| glioma | 0,970 | 0,858 | 0,910 | 379 |
| meningioma | 0,966 | 0,890 | 0,926 | 382 |
| notumor | 0,756 | 1,000 | 0,861 | 223 |
| pituitary | 0,993 | 0,998 | 0,995 | 400 |
| Moyenne macro | 0,921 | 0,936 | 0,923 | 1 384 |

Ces résultats sont reportés tels quels, même s'ils sont en dessous de la validation.

## 6. Calibration et seuil de doute

- **Temperature scaling** : T = 1,245, réglé sur la validation. Les prédictions ne changent pas. ECE en validation : 0,0035 avant, 0,0030 après. **ECE sur le test : 0,044.**
- **Seuil de confiance calibrée : 0,94**, choisi sur la validation (point où l'accuracy couverte est maximale).

| | Cas renvoyés à un humain | Accuracy couverte | Erreurs interceptées | Tumeurs manquées interceptées |
|---|---|---|---|---|
| Validation (656) | 33 (5,0 %) | 0,998 | 7 / 8 | 1 / 1 |
| Test (1 384) | 126 (9,1 %) | 0,966 | 54 / 97 | 38 / 72 |

## 7. La limite : tumeur classée `notumor`

- Presque toute la chute de la validation à la test vient d'une seule confusion : **tumeur → `notumor`** (42 gliomes, 30 méningiomes).
- Le modèle ne rate aucun cerveau sain (spécificité 1,000), mais **classe 6,2 % des tumeurs du test comme saines** (72 sur 1 161), l'erreur la plus grave en contexte médical.
- La validation, tirée du même dossier `Training` que l'entraînement, ne l'a pas détecté : elle partage les caractéristiques du train. Le dossier `Testing` d'origine ne suit pas la même distribution.
- **Cause probable** : le biais de source de l'exploration (`notumor` vient d'une autre source, images plus petites et d'un autre rendu). Le modèle a en partie appris à reconnaître la source plutôt que l'absence de tumeur. Hypothèse cohérente avec l'arbre de décision sur la taille (0,944), **non vérifiée** sur les 72 cas (tailles d'origine, Grad-CAM).
- **Le modèle se trompe avec assurance** : ECE de 0,044 sur le test contre 0,003 en validation, et 34 des 72 tumeurs manquées ont une confiance d'au moins 94 %. Le seuil de doute en intercepte 38, mais 34 tumeurs restent classées saines sans alerte (2,9 % des tumeurs du test). Calibration et seuil, réglés sur une validation de même distribution que le train, ne protègent pas contre un changement de source.
- **Leçon** : un score de validation très élevé sur une classe connue pour être biaisée est un signal d'alerte, pas une réussite.
- **Décision** : documenter la limite, ne pas la corriger. Retoucher le modèle après avoir vu le test reviendrait à le régler sur le test.
- **Pistes pour une v2** (non faites, une v2 devrait déclarer que le test a été vu ou être évaluée sur une autre source) : vérifier le raccourci (tailles d'origine, Grad-CAM des 72 cas), validation construite par source, homogénéisation plus forte des images entre sources, données `notumor` d'une autre provenance.

## 8. Autres limites

- **Origine Kaggle incertaine** : la provenance exacte des images et leur protocole d'acquisition ne sont pas documentés.
- **Pas d'identifiant patient** : impossible de garantir qu'un même patient n'apparaît pas dans plusieurs jeux. Mes regroupements reposent sur la ressemblance des images, pas sur l'identité.
- **Coupes 2D uniquement** : aucune information 3D ni multi-séquences.
- **Retrait massif de `notumor`** : 65,9 % de la classe retirée comme variantes d'une même IRM, d'où un déséquilibre (`notumor` : 8,9 % du train, 16,1 % du test) et peu de cas en validation (59 : une image vaut environ 1,7 point de rappel).
- **Seuil et T** choisis sur une validation de même distribution que le train.

## 9. Avertissement

**Ce modèle n'est pas un dispositif médical.** Il ne doit servir à aucune décision de soin. Les images déposées dans la démo restent dans le navigateur de l'utilisateur.
