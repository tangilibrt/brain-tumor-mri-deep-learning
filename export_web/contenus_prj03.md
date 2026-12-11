# Contenus PRJ-03 : Classification d'IRM de tumeurs cérébrales

Fragments HTML prêts à insérer, un bloc par intercalaire. Chiffres issus de `projet_irm_feuille_de_route.md` et de `reports/test_resnet18_finetune.json`. Les figures référencent `img/prj-03/<nom>.webp` (voir la section `## Légendes` en fin de fichier).

## Données

```html
<h3>Le jeu de données</h3>
<p>J'utilise le jeu Kaggle <code>masoudnickparvar/brain-tumor-mri-dataset</code> : des coupes IRM 2D de cerveau en quatre classes, <code>glioma</code>, <code>meningioma</code>, <code>notumor</code> (pas de tumeur) et <code>pituitary</code> (tumeur hypophysaire). Les fichiers bruts ne sont jamais modifiés : chaque image écartée garde sa raison dans un inventaire.</p>

<h3>Nettoyage</h3>
<ul>
  <li><strong>Doublons exacts</strong> (hash md5) : 187 copies retirées, une image gardée par groupe dans chaque jeu. Aucun doublon exact entre Training et Testing, ni entre deux classes.</li>
  <li><strong>Quasi-doublons</strong> : candidats repérés par hash perceptuel (distance de Hamming ≤ 4), confirmés par corrélation des images réduites à 64 × 64 (≥ 0,98 dans un même jeu, ≥ 0,95 entre Training et Testing, seuil plus permissif là où une fuite coûte cher). Les paires sont regroupées en groupes connexes.</li>
  <li><strong>Labels contradictoires</strong> : un groupe qui mélange plusieurs classes est retiré en entier (2 gliomes en moins dans le test).</li>
  <li><strong>Fuite train/test évitée</strong> : si un groupe touche le test, je garde une image du test et je retire celles du train.</li>
</ul>
<p>Au total, 1 441 images sont retirées (copies exactes comprises), dont 1 187 <code>notumor</code> : 65,9 % de la classe. La source de <code>notumor</code> était massivement pré-augmentée : les groupes sont des variantes (luminosité, contraste, netteté, recadrage) d'une même IRM, parfois à cheval sur Training et Testing. Les garder aurait fait compter jusqu'à 28 fois la même IRM et faussé le test. Les scores publiés sur ce jeu sans ce nettoyage sont probablement optimistes.</p>

<h3>Découpage final</h3>
<p>La validation est tirée du Training nettoyé (15 %, stratifiée par classe, graine 0). Aucun hash n'est commun aux trois jeux.</p>
<table>
  <thead>
    <tr><th>Jeu</th><th>glioma</th><th>meningioma</th><th>notumor</th><th>pituitary</th><th>Total</th></tr>
  </thead>
  <tbody>
    <tr><td>Train</td><td>1 173</td><td>1 084</td><td>331</td><td>1 129</td><td>3 717</td></tr>
    <tr><td>Validation</td><td>207</td><td>191</td><td>59</td><td>199</td><td>656</td></tr>
    <tr><td>Test</td><td>379</td><td>382</td><td>223</td><td>400</td><td>1 384</td></tr>
  </tbody>
</table>
<p><code>notumor</code> ne pèse plus que 8,9 % du train contre 16,1 % du test. L'accuracy n'est donc pas comparable d'un jeu à l'autre : la macro-F1 est la métrique principale. Une loss pondérée compense le déséquilibre.</p>

<h3>Un biais de source</h3>
<p>La taille médiane des images est de 512 × 512 pour les trois classes de tumeurs, contre 230 × 244 pour <code>notumor</code>. Cette classe vient d'une autre source que les tumeurs. Le modèle peut apprendre à reconnaître la source (taille, netteté, bandes de padding, contraste) au lieu de l'absence de tumeur. Pour mesurer ce raccourci, j'ai entraîné un arbre de décision qui ne voit que la largeur et la hauteur d'origine : il prédit <code>notumor</code> à 0,944. Le biais est réel et il pèsera sur les résultats (voir l'intercalaire Résultats).</p>
<figure><img src="img/prj-03/exemples_classes.webp" alt="Grille de 24 IRM d'origine du train, 6 par classe (glioma, meningioma, notumor, pituitary), chacune titrée par sa taille en pixels : 512 × 512 pour presque toutes les tumeurs, tailles variées et souvent plus petites pour notumor." width="1600" height="1144" loading="lazy"><figcaption>Exemples du train par classe, avec la taille d'origine de chaque image : le biais de source se voit à l'œil nu.</figcaption></figure>
```

## Pipeline

```html
<h3>Prétraitement, fait une seule fois</h3>
<p>Les images sont prétraitées une fois puis sauvées en PNG 224 × 224. Toutes les classes passent par exactement les mêmes étapes.</p>
<ul>
  <li><strong>Niveaux de gris</strong> : le jeu mélange des images en modes <code>L</code>, <code>RGB</code> et <code>P</code> (palette). Tout est converti en un canal : une IRM est en noir et blanc, le RGB ne ferait que tripler les données.</li>
  <li><strong>Recadrage</strong> des bordures noires (boîte englobante des pixels au-dessus d'un seuil d'environ 10, à cause du bruit JPEG).</li>
  <li><strong>Padding en carré</strong> avec du noir, image centrée : aucune déformation. 78 % des images sont déjà carrées.</li>
  <li><strong>Redimensionnement à 224 × 224</strong>, la taille d'entraînement d'ImageNet, et un bon compromis de vitesse.</li>
  <li><strong>Normalisation</strong> : μ = 0,1943 et σ = 0,1810 pour le CNN (calculés sur le train prétraité). Pour resnet18, le canal gris est répété 3 fois et normalisé avec les valeurs d'ImageNet.</li>
</ul>

<h3>Augmentations (train uniquement)</h3>
<ul>
  <li>Rotation ±10°, translation ±5 %, zoom de 0,9 à 1,1.</li>
  <li>Luminosité et contraste ±10 %.</li>
  <li>Symétrie horizontale (une tumeur peut être des deux côtés). Pas de symétrie verticale : un cerveau n'est jamais à l'envers.</li>
  <li><strong>Dégradation de résolution</strong> : réduction aléatoire vers une taille comprise entre 112 et 224, puis ré-agrandissement à 224, et léger flou gaussien occasionnel.</li>
</ul>
<p>La dernière augmentation répond au biais de source. Les images <code>notumor</code> sont plus petites et d'un autre rendu : sans elle, la netteté suffirait à deviner la classe. En dégradant au hasard la résolution des images du train, je rends ce signal moins fiable. Cela atténue le raccourci, sans prétendre l'éliminer.</p>
<figure><img src="img/prj-03/batch_augmente.webp" alt="Seize IRM d'un batch d'entraînement après augmentation : rotations et translations légères, contraste modifié, symétries, et plusieurs images floutées par la dégradation de résolution." width="1600" height="487" loading="lazy"><figcaption>Un batch du train après augmentation : certaines images sont volontairement dégradées (réduites puis ré-agrandies).</figcaption></figure>
```

## Architecture

```html
<h3>Baseline : un CNN entraîné de zéro</h3>
<p>Le CNN prend une IRM en niveaux de gris de 1 × 224 × 224 et compte 979 684 paramètres. Cinq blocs identiques (convolution 3 × 3 sans biais, BatchNorm, ReLU, max-pooling 2 × 2) réduisent la taille de moitié à chaque étape, puis un pooling global moyenne chaque carte.</p>
<table>
  <thead>
    <tr><th>Bloc</th><th>Opération</th><th>Sortie</th></tr>
  </thead>
  <tbody>
    <tr><td>Bloc 1</td><td>Conv 1 → 32, BatchNorm, ReLU, MaxPool 2</td><td>32 × 112 × 112</td></tr>
    <tr><td>Bloc 2</td><td>Conv 32 → 64, BatchNorm, ReLU, MaxPool 2</td><td>64 × 56 × 56</td></tr>
    <tr><td>Bloc 3</td><td>Conv 64 → 128, BatchNorm, ReLU, MaxPool 2</td><td>128 × 28 × 28</td></tr>
    <tr><td>Bloc 4</td><td>Conv 128 → 256, BatchNorm, ReLU, MaxPool 2</td><td>256 × 14 × 14</td></tr>
    <tr><td>Bloc 5</td><td>Conv 256 → 256, BatchNorm, ReLU, MaxPool 2</td><td>256 × 7 × 7</td></tr>
    <tr><td>GAP</td><td>AdaptiveAvgPool2d(1), Flatten</td><td>256</td></tr>
    <tr><td>Tête</td><td>Dropout 0,5, Linear 256 → 4</td><td>4 logits</td></tr>
  </tbody>
</table>
<p>Le champ réceptif final est de 94 × 94 pixels, soit environ 42 % de l'image.</p>

<div class="schema-architecture"></div>

<h3>resnet18 et transfer learning</h3>
<p>Un resnet18 pré-entraîné sur ImageNet sait déjà détecter bords, textures et formes. Je remplace sa dernière couche par une <code>Linear(512, 4)</code> et j'adapte le reste aux IRM en deux phases.</p>
<ul>
  <li><strong>Phase 1, extraction</strong> : tout le réseau est gelé sauf la nouvelle tête (2 052 paramètres entraînables). Seule la décision finale apprend.</li>
  <li><strong>Phase 2, fine-tuning</strong> : tout est dégelé (environ 11,2 millions de paramètres), avec un nouvel optimiseur AdamW à deux groupes de taux d'apprentissage.</li>
</ul>
<table>
  <thead>
    <tr><th>Groupe</th><th>Blocs</th><th>lr</th><th>Raison</th></tr>
  </thead>
  <tbody>
    <tr><td>Bas</td><td><code>conv1</code>, <code>bn1</code>, <code>layer1</code>, <code>layer2</code></td><td>1e-5</td><td>Bords et textures valent pour toute image : on les ajuste à peine.</td></tr>
    <tr><td>Haut</td><td><code>layer3</code>, <code>layer4</code>, <code>fc</code></td><td>1e-4</td><td>Les formes complexes d'ImageNet doivent se réorganiser pour les tumeurs : lr 10 fois plus fort.</td></tr>
  </tbody>
</table>
<p>Un lr fort partout abîmerait les filtres de base dès les premières epochs. Un lr faible partout adapterait trop lentement les couches hautes. Je n'ai pas comparé cette version à un lr unique.</p>
```

Cahier des charges du schéma SVG (hors HTML, pour l'agent qui le dessine) :

- Empiler les feature maps du CNN comme des blocs en perspective décroissante, chacun étiqueté avec ses dimensions : 1 × 224 × 224, 32 × 112 × 112, 64 × 56 × 56, 128 × 28 × 28, 256 × 14 × 14, 256 × 7 × 7.
- Entre deux blocs, indiquer l'opération (Conv 3 × 3, BatchNorm, ReLU, MaxPool 2) et la division par deux de la résolution.
- Terminer par le GAP (256), le dropout et la couche Linear vers les 4 logits (glioma, meningioma, notumor, pituitary).
- Ajouter des cotes (flèches de dimension) sur l'entrée 224 et sur la sortie 7, et la mention du champ réceptif de 94 pixels.
- Option : une seconde rangée, plus compacte, pour resnet18 (conv1, layer1 à layer4, fc 512 → 4) avec le groupe lr 1e-5 (conv1 à layer2) et le groupe lr 1e-4 (layer3 à fc) en deux couleurs.

## Entraînement

```html
<h3>Protocole</h3>
<p>Tous les choix (architecture, réglages, seuil) se font sur la validation. Le dossier de test n'est ouvert qu'une seule fois, à la fin. L'entraînement tourne sur Kaggle (GPU T4) : mon portable n'a pas de GPU NVIDIA. Loss pondérée (poids 0,79 / 0,86 / 2,81 / 0,82 pour glioma, meningioma, notumor, pituitary), batch de 32, graine fixée, AdamW avec weight decay 0,01, early stopping sur la loss de validation.</p>

<h3>Les trois runs retenus (validation)</h3>
<table>
  <thead>
    <tr><th>Run</th><th>Réglages</th><th>Macro-F1 val</th><th>Accuracy val</th><th>Rappel le plus faible</th></tr>
  </thead>
  <tbody>
    <tr><td>Baseline CNN, 50 epochs</td><td>AdamW lr 1e-3, cosinus, dropout 0,5, BatchNorm</td><td>0,950</td><td>95,3 %</td><td>0,916 (meningioma)</td></tr>
    <tr><td>resnet18, phase 1</td><td>Tête seule, AdamW lr 1e-3, 8 epochs</td><td>0,832</td><td>83,2 %</td><td>0,660 (meningioma)</td></tr>
    <tr><td>resnet18, fine-tuning</td><td>Tout dégelé, lr 1e-5 (conv1 à layer2) et 1e-4 (layer3 à fc), cosinus 25 epochs, patience 8</td><td>0,988</td><td>98,8 %</td><td>0,974 (meningioma)</td></tr>
  </tbody>
</table>
<ul>
  <li><strong>Baseline</strong> : plateau dès l'epoch 40, meilleure epoch 49, loss d'entraînement et de validation proches (0,12 et 0,13) : pas de surapprentissage, mais le CNN a atteint sa limite. 31 erreurs sur 656 images.</li>
  <li><strong>Phase 1</strong> : sous la baseline, comme attendu. Les filtres ImageNet ne sont pas encore adaptés aux IRM. Le rappel de meningioma s'effondre à 0,660, alors que <code>notumor</code> atteint déjà 1,000 avec des filtres gelés, ce qui va dans le sens du biais de source.</li>
  <li><strong>Fine-tuning</strong> : arrêt à l'epoch 22, meilleure epoch 14, environ 18 s par epoch sur T4. 8 erreurs sur 656 au lieu de 31. Le modèle mémorise le train (loss 0,006 contre 0,041 en validation) : l'early stopping a retenu l'epoch 14 avant que la validation ne se dégrade.</li>
</ul>
<p>Le fine-tuning gagne 3,8 points de macro-F1 sur la baseline. Un rappel <code>notumor</code> de 1,000 en validation était à la fois excellent et suspect : le test a tranché (voir Résultats).</p>
<figure><img src="img/prj-03/courbes_resnet18.webp" alt="Deux graphiques : à gauche la loss d'entraînement et de validation, à droite la macro-F1 de validation, pour la phase 1 (8 epochs) puis le fine-tuning (22 epochs), avec la meilleure epoch de chaque phase marquée." width="1600" height="553" loading="lazy"><figcaption>Courbes de la phase 1 puis du fine-tuning de resnet18, reconstruites depuis le journal d'entraînement. Les courbes de la baseline (entraînée sur Kaggle) n'ont pas été conservées.</figcaption></figure>
```

## Résultats

```html
<h3>Évaluation finale, une seule fois</h3>
<p>Le modèle livré est <code>resnet18_ft</code>, évalué une seule fois sur les 1 384 images du test, avec les réglages figés (T = 1,245, seuil 0,94). Ces chiffres sont son résultat officiel, reportés tels quels, même s'ils sont en dessous de la validation.</p>

<table>
  <thead>
    <tr><th>Métrique</th><th>Test (1 384 images)</th><th>Validation (656 images)</th></tr>
  </thead>
  <tbody>
    <tr><td>Accuracy</td><td>0,930</td><td>0,988</td></tr>
    <tr><td>Macro-F1</td><td>0,923</td><td>0,988</td></tr>
    <tr><td>Rappel glioma</td><td>0,858</td><td>0,995</td></tr>
    <tr><td>Rappel meningioma</td><td>0,890</td><td>0,974</td></tr>
    <tr><td>Rappel notumor</td><td>1,000</td><td>1,000</td></tr>
    <tr><td>Rappel pituitary</td><td>0,998</td><td>0,990</td></tr>
    <tr><td>Précision notumor</td><td>0,756</td><td>0,983</td></tr>
    <tr><td>Sensibilité (tumeur)</td><td>0,938</td><td>0,998</td></tr>
    <tr><td>Spécificité</td><td>1,000</td><td>1,000</td></tr>
    <tr><td>ECE (après T = 1,245)</td><td>0,044</td><td>0,003</td></tr>
  </tbody>
</table>

<h3>Matrice de confusion du test</h3>
<figure><img src="img/prj-03/confusion_test_resnet18_finetune.webp" alt="Matrice de confusion 4 × 4 du modèle resnet18 fine-tuné sur le jeu de test, classes glioma, meningioma, notumor et pituitary."><figcaption>Matrice de confusion sur le test (1 384 images, 97 erreurs).</figcaption></figure>

<h3>Intervalles de confiance et lecture binaire</h3>
<p>Intervalles à 95 % par bootstrap (1 000 tirages) :</p>
<ul>
  <li>accuracy : [0,916 ; 0,942]</li>
  <li>macro-F1 : [0,908 ; 0,937]</li>
  <li>sensibilité : [0,924 ; 0,951]</li>
  <li>spécificité : [1,000 ; 1,000]</li>
</ul>
<p>En lecture binaire « tumeur ou pas de tumeur », la sensibilité est de 0,938 (1 089 tumeurs détectées sur 1 161, 72 manquées) et la spécificité de 1,000 (223 images saines sur 223 bien classées, aucun faux positif). En validation, une seule tumeur sur 597 était manquée.</p>

<aside class="limite-connue">
  <p class="limite-titre">LIMITE CONNUE</p>
  <p><strong>Le modèle classe 72 tumeurs du test comme saines</strong> (42 gliomes et 30 méningiomes), soit 6,2 % des tumeurs. C'est l'erreur la plus grave en contexte médical. Presque toute la chute de la validation (0,988) au test (0,923) vient de cette seule confusion.</p>
  <p><strong>Il se trompe avec assurance</strong> : 34 de ces 72 tumeurs manquées ont une confiance d'au moins 94 %, donc échappent au seuil de doute. L'erreur de calibration atteint 0,044 sur le test contre 0,003 en validation.</p>
  <p><strong>Cause probable : le biais de source</strong> repéré dès l'exploration. <code>notumor</code> vient d'une autre source (images plus petites, autre rendu) : le modèle a en partie appris à reconnaître la source plutôt que l'absence de tumeur. C'est une hypothèse cohérente avec l'arbre de décision sur la taille (0,944), mais je ne l'ai pas vérifiée sur les 72 cas (tailles d'origine, Grad-CAM).</p>
  <p><strong>Pourquoi la validation ne l'a pas vu</strong> : elle est tirée du même dossier que le train et partage ses caractéristiques. Le dossier de test d'origine ne suit pas la même distribution. Un score de validation très élevé sur une classe connue pour être biaisée est un signal d'alerte, pas une réussite.</p>
  <p><strong>Choix assumé</strong> : je documente cette limite au lieu de la corriger. Retoucher le modèle après avoir vu le test reviendrait à le régler sur le test.</p>
</aside>
```

## Interprétabilité

```html
<h3>Où le modèle regarde-t-il ?</h3>
<p>Grad-CAM pondère les cartes d'activation de la dernière couche convolutive (<code>layer4</code>, 512 cartes de 7 × 7) par le gradient du score de la classe prédite. Les zones chaudes sont celles qui ont fait monter ce score. Pour une tumeur, la carte doit tomber sur la tumeur, pas sur le crâne, un texte ou une bordure. Pour <code>notumor</code>, elle doit être répartie sur le cerveau et non sur les bords ou le padding : sinon, c'est le biais de source.</p>
<figure><img src="img/prj-03/gradcam_correctes.webp" alt="Grille d'IRM bien classées de la validation, chacune accompagnée de sa carte de chaleur Grad-CAM superposée."><figcaption>Grad-CAM sur des images de validation bien classées.</figcaption></figure>
<figure><img src="img/prj-03/gradcam_erreurs.webp" alt="IRM de validation mal classées avec deux cartes Grad-CAM chacune, pour la vraie classe et pour la classe prédite."><figcaption>Grad-CAM sur les erreurs de validation : vraie classe et classe prédite.</figcaption></figure>
<figure><img src="img/prj-03/erreurs_resnet18_ft.webp" alt="Les 8 images mal classées de la validation, chacune titrée par sa vraie classe, sa classe prédite et sa confiance."><figcaption>Les 8 erreurs de validation, avec la confiance du modèle.</figcaption></figure>
<p>Ces cartes sont calculées sur la validation. Je n'ai pas appliqué Grad-CAM aux 72 tumeurs manquées du test : l'hypothèse de source reste donc non vérifiée.</p>

<h3>Calibration</h3>
<p>Un modèle bien calibré qui annonce 90 % de confiance a raison 90 % du temps. Le temperature scaling divise les logits par une température T, réglée sur la validation : T = 1,245, ce qui indique une légère surconfiance. Les prédictions ne changent pas, seules les confiances changent. En validation, l'ECE passe de 0,0035 à 0,0030 : le modèle était déjà bien calibré. Sur le test, l'ECE monte à 0,044.</p>
<figure><img src="img/prj-03/calibration_resnet18_ft.webp" alt="Diagramme de fiabilité du modèle resnet18 fine-tuné : accuracy par tranche de confiance, comparée à la diagonale idéale."><figcaption>Diagramme de fiabilité (confiance contre accuracy).</figcaption></figure>
<p>En validation, presque toutes les images sont dans la dernière tranche de confiance : le diagramme informe peu. Sur le test, la calibration réglée en validation ne tient plus.</p>

<h3>Seuil de doute : « avis humain requis »</h3>
<p>Sous un seuil de confiance calibrée de 0,94, le modèle ne tranche pas et renvoie le cas à un humain. Ce seuil, choisi sur la validation, est le point où l'accuracy sur les cas couverts est maximale ; au-delà, la couverture chute sans rien gagner.</p>
<figure><img src="img/prj-03/seuil_doute_resnet18_ft.webp" alt="Courbes de l'accuracy sur les cas couverts et de la couverture en fonction du seuil de confiance, avec le seuil 0,94 retenu."><figcaption>Accuracy couverte et couverture selon le seuil de confiance.</figcaption></figure>
<ul>
  <li><strong>Validation</strong> : 33 cas sur 656 renvoyés à un humain (5,0 %), accuracy de 0,998 sur les cas couverts, 7 erreurs sur 8 interceptées.</li>
  <li><strong>Test</strong> : 126 cas renvoyés (9,1 %), accuracy de 0,966 sur les cas couverts, 54 erreurs sur 97 interceptées et 38 des 72 tumeurs manquées.</li>
</ul>
<p>Il reste donc 34 tumeurs classées saines sans alerte (2,9 % des tumeurs du test). Le seuil réglé sur une validation de même distribution que le train ne protège pas contre un changement de source.</p>
```

## Démo

Fragments de texte à placer dans la page de démonstration.

### Bandeau

```html
<p class="bandeau-demo">Démonstration pédagogique, pas un dispositif médical. Votre image ne quitte pas votre navigateur.</p>
```

### Introduction

```html
<p>Déposez une coupe IRM cérébrale, ou choisissez un exemple dans la galerie. Le modèle resnet18 fine-tuné, exporté au format ONNX, s'exécute dans votre navigateur et propose l'une des quatre classes (glioma, meningioma, notumor, pituitary) avec ses probabilités. Sous le seuil de confiance de 0,94, la page affiche « avis humain requis ».</p>
```

### Rappel de la limite

```html
<p>Sur le test officiel, ce modèle classe 72 tumeurs sur 1 161 comme saines, souvent avec une forte confiance.</p>
<p>Une réponse « pas de tumeur » ne prouve donc rien : voir l'intercalaire Résultats.</p>
```

### Note pour un cas d'échec de la galerie

```html
<p>Cet exemple fait partie des erreurs du modèle : une tumeur est classée comme saine.</p>
<p>Il illustre la limite documentée dans l'intercalaire Résultats, il n'est pas là par hasard.</p>
```

### Rappel pour une image déposée

```html
<p>Ce modèle n'a vu que des coupes 2D de ce jeu de données et échoue sur des images d'autres sources, d'autres appareils ou d'autres formats. Le résultat sur votre image n'a aucune valeur médicale.</p>
```

### Attribution du dataset

```html
<p>Jeu de données : Brain Tumor MRI Dataset, Kaggle, auteur masoudnickparvar. Licence : [LICENCE].</p>
```

## Journal

```html
<ul>
  <li><strong>Tout convertir en niveaux de gris</strong> : le jeu mélange les modes L, RGB et P, et une IRM est en noir et blanc. Le RGB triplerait seulement la taille des données ; la conversion applique aussi la palette des images P.</li>
  <li><strong>Entrée en 224 × 224, avec recadrage puis padding en carré</strong> : c'est la taille d'ImageNet et elle garde la vitesse d'itération (une taille de 512 rendrait chaque epoch environ 5 fois plus lente). Le padding évite toute déformation.</li>
  <li><strong>Retirer les doublons exacts avant le découpage</strong> : si des copies tombaient dans le train et la validation, le modèle serait évalué sur des images déjà vues.</li>
  <li><strong>Retirer les quasi-doublons, dont 65,9 % des notumor</strong> : ce sont des variantes augmentées d'une même IRM, certaines à cheval sur Training et Testing. Les garder fausserait le test.</li>
  <li><strong>Dégrader la résolution à l'entraînement</strong> : <code>notumor</code> vient d'une autre source, plus petite. Réduire puis ré-agrandir au hasard rend la netteté moins informative sur la classe.</li>
  <li><strong>Macro-F1 comme métrique principale, avec loss pondérée</strong> : <code>notumor</code> ne fait que 8,9 % du train contre 16,1 % du test, l'accuracy n'est pas comparable d'un jeu à l'autre.</li>
  <li><strong>Entraîner sur Kaggle (GPU T4)</strong> : le portable n'a pas de GPU NVIDIA ; environ 18 s par epoch en fine-tuning.</li>
  <li><strong>Fine-tuner resnet18 avec deux groupes de lr (1e-5 et 1e-4)</strong> : les couches basses (bords, textures) servent à toute image, les hautes doivent se réorganiser. Résultat : macro-F1 de validation de 0,988 contre 0,950 pour la baseline.</li>
  <li><strong>Figer T = 1,245 et le seuil 0,94 sur la validation avant le test</strong> : pour que l'évaluation finale reste unique et ne serve à régler aucun choix.</li>
  <li><strong>Documenter la limite plutôt que la corriger après avoir vu le test</strong> : corriger reviendrait à régler le modèle sur le test. La limite montre aussi la méthode : biais repéré à l'exploration, confirmé au test.</li>
</ul>
```

## Carte du dossier

```html
Classification d'IRM de tumeurs cérébrales
Deep learning · Transfer learning · ONNX
8 intercalaires · démo
EN LIGNE
```

## Légendes

| Fichier PNG source | Nom WebP | Alt | Légende |
|---|---|---|---|
| confusion_test_resnet18_finetune.png | confusion_test_resnet18_finetune.webp | Matrice de confusion 4 × 4 du modèle resnet18 fine-tuné sur le jeu de test, classes glioma, meningioma, notumor et pituitary. | Matrice de confusion sur le test (1 384 images, 97 erreurs). |
| gradcam_correctes.png | gradcam_correctes.webp | Grille d'IRM bien classées de la validation, chacune accompagnée de sa carte de chaleur Grad-CAM superposée. | Grad-CAM sur des images de validation bien classées. |
| gradcam_erreurs.png | gradcam_erreurs.webp | IRM de validation mal classées avec deux cartes Grad-CAM chacune, pour la vraie classe et pour la classe prédite. | Grad-CAM sur les erreurs de validation : vraie classe et classe prédite. |
| erreurs_resnet18_ft.png | erreurs_resnet18_ft.webp | Les 8 images mal classées de la validation, chacune titrée par sa vraie classe, sa classe prédite et sa confiance. | Les 8 erreurs de validation, avec la confiance du modèle. |
| calibration_resnet18_ft.png | calibration_resnet18_ft.webp | Diagramme de fiabilité du modèle resnet18 fine-tuné : accuracy par tranche de confiance, comparée à la diagonale idéale. | Diagramme de fiabilité (confiance contre accuracy). |
| seuil_doute_resnet18_ft.png | seuil_doute_resnet18_ft.webp | Courbes de l'accuracy sur les cas couverts et de la couverture en fonction du seuil de confiance, avec le seuil 0,94 retenu. | Accuracy couverte et couverture selon le seuil de confiance. |
