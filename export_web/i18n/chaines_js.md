# Chaînes françaises visibles dans les fichiers JS (S1, inventaire)

Fichiers lus en lecture seule : `js/mnist.js`, `js/irm.js`, `js/demo_irm.js`, `js/bureau.js` (PORTFOLIO_DIR).
Clés ajoutées dans `PORTFOLIO_DIR\i18n\fr.json` (préfixes `js_*`). Les variables sont entre accolades.

| fichier | ligne | chaîne actuelle | clé | variables |
|---|---|---|---|---|
| mnist.js | 17 | `onnxruntime-web introuvable (CDN jsDelivr inaccessible)` | js_mnist_erreur_ort_absent | |
| mnist.js | 22 | `'fichier absent : ' + url + ' (HTTP ' + statut + ')'` | js_mnist_erreur_fichier_absent | url, statut |
| mnist.js | 29 | même forme (fichier ONNX) | js_mnist_erreur_fichier_absent | url, statut |
| mnist.js | 56 | `modèle non chargé` | js_mnist_erreur_non_charge | |
| mnist.js | 215 | `'Erreur pendant la prédiction : ' + message` | js_mnist_erreur_prediction | message |
| mnist.js | 222 | `Modèle en chargement…` | js_mnist_etat_chargement | |
| mnist.js | 229 | `Modèle prêt : dessinez un chiffre.` | js_mnist_etat_pret | |
| mnist.js | 234 | `'Modèle indisponible : ' + message` | js_mnist_erreur_indisponible | message |
| irm.js | 31, 92 | `onnxruntime-web introuvable (CDN jsDelivr inaccessible)` | js_irm_erreur_ort_absent | |
| irm.js | 42 | `nom + ' inaccessible : ' + url + ' (' + message + ')'` | js_irm_erreur_telechargement_inaccessible | nom, url, message |
| irm.js | 45 | `nom + ' introuvable : ' + url + ' (HTTP ' + statut + ')'` | js_irm_erreur_telechargement_introuvable | nom, url, statut |
| irm.js | 106 | nom passé à telecharger : `modèle` | js_irm_nom_modele | |
| irm.js | 107 | nom passé à telecharger : `poids de la couche finale` | js_irm_nom_poids_fc | |
| irm.js | 99 | `'configuration inaccessible : ' + url + ' (' + message + ')'` | js_irm_erreur_config_inaccessible | url, message |
| irm.js | 102 | `'configuration introuvable : ' + url + ' (HTTP ' + statut + ')'` | js_irm_erreur_config_introuvable | url, statut |
| irm.js | 110 | `'poids de la couche finale invalides : ' + recu + ' octets au lieu de ' + attendu` | js_irm_erreur_poids_invalides | recu, attendu |
| irm.js | 119 | `'création de la session impossible : ' + message` | js_irm_erreur_session | message |
| irm.js | 169 | `modèle non chargé : appelez IRM.charger d'abord` | js_irm_erreur_non_charge | |
| demo_irm.js | 11 | libellés de secours : `Gliome`, `Méningiome`, `Pas de tumeur`, `Tumeur hypophysaire` (utilisés si `config.libelles` absent) | js_demo_libelle_glioma, js_demo_libelle_meningioma, js_demo_libelle_notumor, js_demo_libelle_pituitary | |
| demo_irm.js | 41 | `< 0,1 %` | js_demo_pourcent_faible | |
| demo_irm.js | 44 | `valeur + ' Mo'` (fonction mo) | js_demo_format_mo | valeur |
| demo_irm.js | 117 | aria-label de la progression : `Téléchargement du modèle` | js_demo_progression_aria | |
| demo_irm.js | 134 | `'Téléchargement du modèle : ' + recu + ' sur ' + total + ' (' + pourcentage + ' %)'` | js_demo_telechargement_total | recu, total, pourcentage |
| demo_irm.js | 138 | `'Téléchargement du modèle : ' + recu` | js_demo_telechargement_seul | recu |
| demo_irm.js | 146 | `Chargement de la galerie…` | js_demo_galerie_chargement | |
| demo_irm.js | 148 | `'galerie introuvable (HTTP ' + statut + ')'` | js_demo_erreur_galerie_introuvable | statut |
| demo_irm.js | 158-159 | aria-label `'Exemple ' + numero + ', vraie classe : ' + classe` suivi de `, cas d'échec connu` si cas d'échec | js_demo_vignette_aria, js_demo_suffixe_echec | numero, classe, suffixe_echec |
| demo_irm.js | 167 | `CAS D'ÉCHEC CONNU` (étiquette sur la vignette) | js_demo_tag_echec | |
| demo_irm.js | 175 | `La galerie est vide.` | js_demo_galerie_vide | |
| demo_irm.js | 178 | `'Galerie indisponible (' + erreur + '). Vous pouvez tout de même déposer une image. '` | js_demo_galerie_indisponible | erreur |
| demo_irm.js | 179, 245 | `Réessayer` (bouton) | js_demo_bouton_reessayer | |
| demo_irm.js | 203 | `Lecture de l'exemple…` | js_demo_etat_lecture_exemple | |
| demo_irm.js | 205 | `'exemple introuvable (HTTP ' + statut + ')'` | js_demo_erreur_exemple_introuvable | statut |
| demo_irm.js | 210 | `Format non supporté : choisissez une image PNG ou JPEG.` | js_demo_erreur_format | |
| demo_irm.js | 218 | `scripts de la démo introuvables` | js_demo_erreur_scripts | |
| demo_irm.js | 219 | `Téléchargement du modèle…` | js_demo_etat_telechargement_modele | |
| demo_irm.js | 224 | `Calcul en cours…` | js_demo_etat_calcul | |
| demo_irm.js | 240-243 | préfixes d'erreur : `Impossible de lire l'image : `, `Le modèle n'a pas pu être chargé : `, `Fichier illisible ou image inattendue : `, `Le calcul a échoué : ` (choisi selon l'étape) | js_demo_erreur_prefixe_fichier, js_demo_erreur_prefixe_modele, js_demo_erreur_prefixe_image, js_demo_erreur_prefixe_calcul | message (concaténé) |
| demo_irm.js | 244 | `erreur inconnue` (si pas de message) | js_demo_erreur_inconnue | |
| demo_irm.js | 257 | option du sélecteur : `classe + ' (prédite)'` | js_demo_option_predite | classe |
| demo_irm.js | 266 | `'confiance ' + valeur` | js_demo_confiance | valeur |
| demo_irm.js | 285 | `'Vraie classe : ' + classe` | js_demo_vraie_classe | classe |
| demo_irm.js | 287 | `Cet exemple fait partie des erreurs du modèle : une tumeur est classée comme saine.` | js_demo_echec_explication | |
| demo_irm.js | 289-294 | `Il illustre la limite documentée dans l'` + lien `intercalaire Résultats` + `, il n'est pas là par hasard.` | js_demo_echec_suite, js_demo_echec_lien | lien |
| demo_irm.js | 298 | `Ce modèle n'a vu que des coupes 2D ... n'a aucune valeur médicale.` | js_demo_note_fichier | |
| bureau.js | 60 | libellé de cellule `Titre` (cartouche) | js_bureau_cartouche_titre | |
| bureau.js | 61 | libellé `N°` | js_bureau_cartouche_num | |
| bureau.js | 62 | libellé `Échelle` | js_bureau_cartouche_echelle | |
| bureau.js | 63 | libellé `Dessiné` | js_bureau_cartouche_dessine | |
| bureau.js | 64 | libellé `Folio` | js_bureau_cartouche_folio | |

## Non exportées (volontairement)

- Messages console uniquement (non visibles) : `console.warn` irm.js 80, `console.error` mnist.js 214 et 233, demo_irm.js 237.
- Nom propre `T. LIBERT` (bureau.js 63) et `PRJ-01` (bureau.js 148, identifiant de dossier en majuscules) : pas de traduction.
- Sous-titre tapé (`data-frappe`, index.html) : texte anglais, traité par bureau.js 16-23.
- Réticule `X ... · Y ...` (bureau.js 45) : axes, pas du français.
- Date `jj/mm/aaaa` (bureau.js 9-13) et séparateurs décimaux : voir points d'attention.

## Points d'attention pour S2

1. **Nombres et unités** : les fonctions `pourcent` (mnist.js 97), la valeur d'accuracy (mnist.js 227), `pct` et `mo` (demo_irm.js 42, 44, 135) remplacent le point par une virgule décimale et ajoutent `%` ou `Mo`. Il faut les localiser (séparateur et espace), les clés `js_demo_format_mo` et `js_demo_pourcent_faible` ne couvrent que la forme française.
2. **Variables construites par concaténation** : les clés ci-dessus sont des modèles à interpolation `{nom}`. Le module de traduction doit les assembler au même endroit que le code d'origine (le texte est composé en plusieurs morceaux dans demo_irm.js 134-135, 289-294 et 240-244).
3. **Cartouches** : bureau.js 57-66 reconstruit le contenu de `.cartouche` avec `innerHTML` à partir de `data-titre`, `data-num`, `data-echelle`, `data-folio`. Les attributs `data-titre` sont traduits par `data-i18n-attr` dans index.html. Ils doivent être traduits avant l'exécution de bureau.js, sinon le cartouche reste en français.
4. **Libellés de classes** : `config.libelles` (resnet18_irm.json) prime sur les libellés de secours de demo_irm.js 11.
5. **Texte initial des zones JS** : `#etat` (mnist, index.html 177) et le placeholder de la galerie (index.html 594) sont remplacés par le JS. Ils ne sont pas marqués, leur texte est en js_mnist_etat_chargement et js_demo_galerie_chargement.
