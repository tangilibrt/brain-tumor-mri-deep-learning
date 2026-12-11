# -*- coding: utf-8 -*-
"""S1 : pose les attributs i18n dans index.html (portfolio) et écrit i18n/fr.json.

Source : copie de sauvegarde index_avant_i18n.html (état avant transformation).
Sortie : PORTFOLIO_DIR/index.html et PORTFOLIO_DIR/i18n/fr.json.
Chaque entrée est vérifiée : une entrée qui ne trouve aucun élément non marqué arrête le script.
"""
import json
import pathlib
import re
import sys

SRC = pathlib.Path(r"C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/index_avant_i18n.html")
PORTFOLIO = pathlib.Path(r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io")
DST = PORTFOLIO / "index.html"
FR = PORTFOLIO / "i18n" / "fr.json"

WS = r"[\s\u00a0\u202f]+"


def ws_pat(s):
    return WS.join(re.escape(t) for t in s.split())


values = {}


def add_value(key, val):
    if key in values:
        sys.exit("cle en double : " + key)
    values[key] = val


# ---------- Entrées DOM : ('T'|'M', tag, head, key) ----------
# T : texte simple (data-i18n), M : HTML riche (data-i18n-html).
# head : fragment unique du contenu (recherche n'importe où dans l'élément) ;
#        préfixe '=' : contenu exact. Les espaces sont tolérés (espace insécable).
def apply_elem(html, mode, tag, head, key):
    exact = head.startswith("=")
    if exact:
        head = head[1:]
    close = "</%s>" % tag
    pat = re.compile(r"(<%s(?:\s[^>]*)?>)((?:(?!%s)(?!<%s[\s>]).)*?)(%s)" % (tag, re.escape(close), tag, re.escape(close)), re.S)
    for m in pat.finditer(html):
        opent, inner, cl = m.group(1), m.group(2), m.group(3)
        if "data-i18n" in opent:
            continue
        if exact:
            if not re.fullmatch(ws_pat(head), inner.strip()):
                continue
        elif not re.search(ws_pat(head), inner):
            continue
        if mode == "T" and "<" in inner:
            sys.exit("T avec balise interne, passer en M : %s %s" % (tag, head))
        attr = "data-i18n" if mode == "T" else "data-i18n-html"
        new_open = opent[:-1] + ' %s="%s">' % (attr, key)
        add_value(key, inner)
        return html[: m.start()] + new_open + inner + cl + html[m.end():]
    sys.exit("introuvable : %s %s %s" % (mode, tag, head))


# ---------- Entrées enveloppe : texte unique dans un nœud texte ----------
def apply_wrap(html, text, key):
    ms = list(re.finditer(ws_pat(text), html))
    if len(ms) != 1:
        sys.exit("W non unique (%d) : %s" % (len(ms), text))
    m = ms[0]
    val = m.group(0)
    add_value(key, val)
    return html[: m.start()] + '<span data-i18n="%s">%s</span>' % (key, val) + html[m.end():]


# ---------- Entrées attributs : ('A', tag, probe, {attr: key}) ----------
def apply_attrs(html, tag, probe, mapping):
    target = None
    for m in re.finditer(r"<%s(?:\s[^>]*)?>" % tag, html):
        t = m.group(0)
        if "data-i18n" in t or probe not in t:
            continue
        target = m
        break
    if target is None:
        sys.exit("A introuvable : %s %s" % (tag, probe))
    t = target.group(0)
    extra = ""
    pairs = []
    for name, key in mapping.items():
        mm = re.search(r'\s%s="([^"]*)"' % re.escape(name), t)
        if not mm:
            sys.exit("attribut absent : %s dans %s" % (name, t))
        add_value(key, mm.group(1))
        if name == "src":
            extra += ' data-i18n-src="%s"' % key
        else:
            pairs.append("%s:%s" % (name, key))
    if pairs:
        extra += ' data-i18n-attr="%s"' % ";".join(pairs)
    new_t = t[:-1] + extra + ">"
    return html[: target.start()] + new_t + html[target.end():]


def img_entry(src_probe, alt_key, src_key):
    return ("A", "img", src_probe, {"src": src_key, "alt": alt_key})


ENTRIES = [
    # ---- En-tête du document ----
    ("T", "title", "Tanguy Libert · Bureau", "meta_titre"),
    ("A", "meta", 'name="description"', {"content": "meta_description"}),

    # ---- Cartouche-titre ----
    ("T", "p", "BUREAU D'ÉTUDES", "accueil_cartouche_surtitre"),
    ("T", "small", "=Dessiné", "accueil_cartouche_label_dessine"),
    ("T", "small", "=Révision", "accueil_cartouche_label_revision"),
    ("T", "small", "=Date", "accueil_cartouche_label_date"),

    # ---- Fiche d'identité ----
    ("T", "h2", "Fiche d'identité", "accueil_fiche_titre"),
    ("A", "img", 'src="img/photo.webp"', {"alt": "accueil_fiche_photo_alt"}),
    ("T", "dt", "=Nom", "accueil_fiche_nom_label"),
    ("T", "dt", "=Statut", "accueil_fiche_statut_label"),
    ("T", "dd", "Élève ingénieur, apprenti", "accueil_fiche_statut"),
    ("T", "dt", "=Formation", "accueil_fiche_formation_label"),
    ("T", "dd", "EFREI Paris, cycle ingénieur", "accueil_fiche_formation"),
    ("T", "dt", "=Poste", "accueil_fiche_poste_label"),
    ("T", "dd", "Data Lab (aéronautique)", "accueil_fiche_poste"),
    ("T", "dt", "=Start-up", "accueil_fiche_startup_label"),
    ("T", "dd", "Co-fondateur de TrueFalse", "accueil_fiche_startup"),
    ("T", "dt", "=Je cherche", "accueil_fiche_recherche_label"),
    ("T", "dd", "Stage de fin d'études", "accueil_fiche_recherche"),
    ("T", "dt", "=Intérêts", "accueil_fiche_interets_label"),
    ("T", "dd", "Aviation, simulation de vol", "accueil_fiche_interets"),
    ("T", "h3", "Contact", "accueil_fiche_contact_titre"),
    ("T", "span", "=Mail", "accueil_fiche_contact_mail_label"),
    ("T", "p", "toutes les démos tournent", "accueil_fiche_annotation"),

    # ---- Dossiers ----
    ("T", "h2", "DOSSIERS EN COURS", "accueil_dossiers_titre"),
    ("T", "small", "DOSSIER N° PRJ-01", "accueil_dossier_prj01_numero"),
    ("T", "strong", "Reconnaissance de chiffres manuscrits", "accueil_dossier_prj01_titre"),
    ("T", "span", "2 planches · démo", "accueil_dossier_prj01_contenu"),
    ("T", "span", "EN LIGNE", "accueil_dossier_prj01_tampon"),
    ("T", "small", "DOSSIER N° PRJ-02", "accueil_dossier_prj02_numero"),
    ("T", "strong", "Atterrissage automatique", "accueil_dossier_prj02_titre"),
    ("T", "small", "Apprentissage par renforcement", "accueil_dossier_prj02_sous_titre"),
    ("T", "span", "avant-projet", "accueil_dossier_prj02_contenu"),
    ("T", "span", "EN ÉTUDE", "accueil_dossier_prj02_tampon"),
    ("T", "small", "DOSSIER N° PRJ-03", "accueil_dossier_prj03_numero"),
    ("T", "strong", "Classification d'IRM de tumeurs cérébrales", "accueil_dossier_prj03_titre"),
    ("T", "span", "8 intercalaires · démo", "accueil_dossier_prj03_contenu"),
    ("T", "span", "EN LIGNE", "accueil_dossier_prj03_tampon"),
    ("W", "ouvrez un dossier", "accueil_fleche_texte"),

    # ---- Barre du dossier ouvert ----
    ("W", "Refermer le dossier", "dossier_bouton_refermer"),

    # ---- PRJ-01 ----
    ("T", "p", "PL-01 · DÉMONSTRATION", "prj01_planche_surtitre"),
    ("T", "h2", "Reconnaissance de chiffres manuscrits", "prj01_planche_titre"),
    ("T", "figcaption", "VUE A · dessinez un chiffre", "prj01_vue_a_legende"),
    ("A", "canvas", 'id="dessin"', {"aria-label": "prj01_dessin_aria"}),
    ("W", "Effacer", "prj01_bouton_effacer"),
    ("T", "p", "RÉSULTAT · inférence", "prj01_vue_res_legende"),
    ("T", "span", "Confiance", "prj01_confiance_label"),
    ("T", "span", "Seuil de rejet 60", "prj01_seuil_rejet"),
    ("T", "figcaption", "DÉTAIL B · 5:1", "prj01_detail_b_legende"),
    ("A", "canvas", 'id="apercu"', {"aria-label": "prj01_apercu_aria"}),
    ("A", "div", 'id="barres"', {"aria-label": "prj01_barres_aria"}),
    ("T", "li", "Dessin 280²", "prj01_chaine_dessin"),
    ("T", "li", "Boîte englobante", "prj01_chaine_boite"),
    ("T", "li", "Carré", "prj01_chaine_carre"),
    ("T", "li", "Centre de masse", "prj01_chaine_centre"),
    ("T", "li", "Normalisation", "prj01_chaine_normalisation"),
    ("T", "figcaption", "COUPE C-C", "prj01_coupe_legende"),
    ("A", "div", 'data-titre="Chiffres manuscrits"', {"data-titre": "prj01_cartouche_titre"}),
    ("T", "p", "FICHE DE SPÉCIFICATIONS · PRJ-01", "prj01_fiche_ref"),
    ("A", "section", 'aria-label="Fiche de spécifications"', {"aria-label": "prj01_fiche_aria"}),
    ("T", "h3", "=Objectif", "prj01_fiche_objectif_titre"),
    ("T", "p", "Reconnaître un chiffre dessiné", "prj01_fiche_objectif_texte"),
    ("T", "h3", "Caractéristiques", "prj01_fiche_caracteristiques_titre"),
    ("T", "dt", "=Données", "prj01_fiche_donnees_label"),
    ("T", "dd", "MNIST : 55 000 train", "prj01_fiche_donnees"),
    ("T", "dt", "=Modèle", "prj01_fiche_modele_label"),
    ("T", "dd", "CNN_GAP : 3 conv", "prj01_fiche_modele"),
    ("T", "dt", "=Paramètres", "prj01_fiche_parametres_label"),
    ("T", "dt", "=Entraînement", "prj01_fiche_entrainement_label"),
    ("T", "dd", "AdamW (lr 1e-3", "prj01_fiche_entrainement"),
    ("T", "dt", "=Régularisation", "prj01_fiche_regularisation_label"),
    ("T", "dd", "augmentation (±10°", "prj01_fiche_regularisation"),
    ("T", "dt", "=Val. accuracy", "prj01_fiche_val_accuracy_label"),
    ("T", "h3", "Démarche", "prj01_fiche_demarche_titre"),
    ("T", "li", "MLP de référence", "prj01_demarche_1"),
    ("T", "li", "Ablation, une technique", "prj01_demarche_2"),
    ("T", "li", "Global average pooling", "prj01_demarche_3"),
    ("T", "li", "Prétraitement « à la MNIST »", "prj01_demarche_4"),
    ("T", "li", "Prétraitement réécrit en JavaScript", "prj01_demarche_5"),
    ("T", "h3", "Outils", "prj01_fiche_outils_titre"),
    ("M", "p", "code source :", "prj01_fiche_code_source"),

    # ---- PRJ-02 ----
    ("T", "p", "PL-02 · AVANT-PROJET", "prj02_planche_surtitre"),
    ("T", "h2", "Atterrissage automatique par renforcement", "prj02_planche_titre"),
    ("A", "svg", 'class="croquis"', {"aria-label": "prj02_croquis_aria"}),
    ("T", "text", "=PISTE", "prj02_croquis_piste"),
    ("T", "text", "PLAN DE DESCENTE", "prj02_croquis_plan_descente"),
    ("T", "text", "=AGENT", "prj02_croquis_agent"),
    ("T", "p", "NOTA : croquis de principe", "prj02_nota"),
    ("A", "div", 'data-titre="Atterrissage RL"', {"data-titre": "prj02_cartouche_titre"}),
    ("T", "p", "FICHE DE SPÉCIFICATIONS · PRJ-02", "prj02_fiche_ref"),
    ("A", "section", 'aria-label="Fiche de spécifications"', {"aria-label": "prj02_fiche_aria"}),
    ("T", "h3", "=Objectif", "prj02_fiche_objectif_titre"),
    ("T", "p", "Entraîner un agent", "prj02_fiche_objectif_texte"),
    ("T", "h3", "Pistes envisagées", "prj02_fiche_pistes_titre"),
    ("T", "dt", "=Environnement", "prj02_fiche_environnement_label"),
    ("T", "dd", "simulateur de vol", "prj02_fiche_environnement"),
    ("T", "dt", "=Observation", "prj02_fiche_observation_label"),
    ("T", "dd", "altitude, vitesses", "prj02_fiche_observation"),
    ("T", "dt", "=Actions", "prj02_fiche_actions_label"),
    ("T", "dd", "profondeur, ailerons", "prj02_fiche_actions"),
    ("T", "dt", "=Récompense", "prj02_fiche_recompense_label"),
    ("T", "dd", "suivre le plan", "prj02_fiche_recompense"),
    ("T", "dt", "=Algorithmes", "prj02_fiche_algorithmes_label"),
    ("T", "h3", "État", "prj02_fiche_etat_titre"),
    ("T", "p", "Avant-projet. Le dossier", "prj02_fiche_etat_texte"),
    ("T", "p", "prochaine étape", "prj02_fiche_prochaine_etape"),

    # ---- PRJ-03 : en-tête et onglets ----
    ("T", "p", "PRJ-03 · DOSSIER COMPLET", "prj03_entete_surtitre"),
    ("T", "h2", "Classification d'IRM de tumeurs cérébrales", "prj03_entete_titre"),
    ("A", "div", 'role="tablist"', {"aria-label": "prj03_onglets_aria"}),
    ("T", "span", "=Données", "prj03_onglet_donnees"),
    ("T", "span", "=Pipeline", "prj03_onglet_pipeline"),
    ("T", "span", "=Architecture", "prj03_onglet_architecture"),
    ("T", "span", "=Entraînement", "prj03_onglet_entrainement"),
    ("T", "span", "=Résultats", "prj03_onglet_resultats"),
    ("T", "span", "=Interprétabilité", "prj03_onglet_interpretabilite"),
    ("T", "span", "=Démo", "prj03_onglet_demo"),
    ("T", "span", "=Journal", "prj03_onglet_journal"),

    # ---- PRJ-03 : Données ----
    ("T", "p", "PRJ-03 · DONNÉES", "prj03_donnees_ref"),
    ("T", "h3", "Le jeu de données", "prj03_donnees_jeu_titre"),
    ("M", "p", "J'utilise le jeu Kaggle", "prj03_donnees_jeu_texte"),
    ("T", "h3", "Nettoyage", "prj03_donnees_nettoyage_titre"),
    ("M", "li", "<strong>Doublons exacts</strong>", "prj03_donnees_nettoyage_doublons"),
    ("M", "li", "<strong>Quasi-doublons</strong>", "prj03_donnees_nettoyage_quasi"),
    ("M", "li", "<strong>Labels contradictoires</strong>", "prj03_donnees_nettoyage_labels"),
    ("M", "li", "<strong>Fuite train/test évitée</strong>", "prj03_donnees_nettoyage_fuite"),
    ("M", "p", "Au total, 1 441 images", "prj03_donnees_nettoyage_bilan"),
    ("T", "h3", "Découpage final", "prj03_donnees_decoupage_titre"),
    ("T", "p", "La validation est tirée du Training", "prj03_donnees_decoupage_texte"),
    ("T", "th", "=Jeu", "prj03_donnees_tableau_jeu"),
    ("T", "th", "=Total", "prj03_donnees_tableau_total"),
    ("T", "td", "=Train", "prj03_donnees_tableau_train"),
    ("T", "td", "=Validation", "prj03_donnees_tableau_validation"),
    ("T", "td", "=Test", "prj03_donnees_tableau_test"),
    ("M", "p", "<code>notumor</code> ne pèse", "prj03_donnees_decoupage_notumor"),
    ("T", "h3", "Un biais de source", "prj03_donnees_biais_titre"),
    ("M", "p", "La taille médiane des images", "prj03_donnees_biais_texte"),
    img_entry('src="img/prj-03/exemples_classes.webp"', "prj03_donnees_figure_alt", "prj03_donnees_figure_src"),
    ("T", "figcaption", "Exemples du train par classe", "prj03_donnees_figure_legende"),

    # ---- PRJ-03 : Pipeline ----
    ("T", "p", "PRJ-03 · PIPELINE", "prj03_pipeline_ref"),
    ("T", "h3", "Prétraitement, fait une seule fois", "prj03_pipeline_pretraitement_titre"),
    ("T", "p", "Les images sont prétraitées", "prj03_pipeline_intro"),
    ("M", "li", "<strong>Niveaux de gris</strong>", "prj03_pipeline_gris"),
    ("M", "li", "<strong>Recadrage</strong>", "prj03_pipeline_recadrage"),
    ("M", "li", "<strong>Padding en carré</strong>", "prj03_pipeline_padding"),
    ("M", "li", "<strong>Redimensionnement à 224", "prj03_pipeline_redimensionnement"),
    ("M", "li", "<strong>Normalisation</strong>", "prj03_pipeline_normalisation"),
    ("T", "h3", "Augmentations (train uniquement)", "prj03_pipeline_augmentations_titre"),
    ("T", "li", "Rotation ±10°", "prj03_pipeline_aug_rotation"),
    ("T", "li", "Luminosité et contraste", "prj03_pipeline_aug_luminosite"),
    ("T", "li", "Symétrie horizontale", "prj03_pipeline_aug_symetrie"),
    ("M", "li", "<strong>Dégradation de résolution</strong>", "prj03_pipeline_aug_degradation"),
    ("M", "p", "La dernière augmentation répond", "prj03_pipeline_aug_explication"),
    img_entry('src="img/prj-03/batch_augmente.webp"', "prj03_pipeline_figure_alt", "prj03_pipeline_figure_src"),
    ("T", "figcaption", "Un batch du train", "prj03_pipeline_figure_legende"),

    # ---- PRJ-03 : Architecture ----
    ("T", "h3", "Baseline : un CNN entraîné de zéro", "prj03_architecture_baseline_titre"),
    ("T", "p", "Le CNN prend une IRM", "prj03_architecture_baseline_texte"),
    ("T", "th", "=Bloc", "prj03_architecture_tableau_bloc"),
    ("T", "th", "=Opération", "prj03_architecture_tableau_operation"),
    ("T", "th", "=Sortie", "prj03_architecture_tableau_sortie"),
    ("T", "td", "=Bloc 1", "prj03_architecture_tableau_bloc1"),
    ("T", "td", "=Bloc 2", "prj03_architecture_tableau_bloc2"),
    ("T", "td", "=Bloc 3", "prj03_architecture_tableau_bloc3"),
    ("T", "td", "=Bloc 4", "prj03_architecture_tableau_bloc4"),
    ("T", "td", "=Bloc 5", "prj03_architecture_tableau_bloc5"),
    ("T", "td", "=Tête", "prj03_architecture_tableau_tete"),
    ("T", "p", "Le champ réceptif final", "prj03_architecture_champ_receptif"),
    ("T", "title", "Schéma des deux architectures", "prj03_architecture_schema_titre"),
    ("T", "desc", "Première ligne", "prj03_architecture_schema_desc"),
    ("T", "text", "A · CNN BASELINE", "prj03_architecture_schema_titre_a"),
    ("T", "text", "=Entrée", "prj03_architecture_schema_entree_cnn"),
    ("T", "text", "=Bloc 1", "prj03_architecture_schema_bloc1"),
    ("T", "text", "=Bloc 2", "prj03_architecture_schema_bloc2"),
    ("T", "text", "=Bloc 3", "prj03_architecture_schema_bloc3"),
    ("T", "text", "=Bloc 4", "prj03_architecture_schema_bloc4"),
    ("T", "text", "=Bloc 5", "prj03_architecture_schema_bloc5"),
    ("T", "text", "=Entrée", "prj03_architecture_schema_entree_resnet"),
    ("T", "text", "Chaque bloc : Conv 3", "prj03_architecture_schema_note_bloc"),
    ("T", "text", "Champ réceptif final", "prj03_architecture_schema_note_champ"),
    ("T", "text", "=4 sorties", "prj03_architecture_schema_sorties"),
    ("T", "text", "B · RESNET18", "prj03_architecture_schema_titre_b"),
    ("T", "text", "conv1 à layer2", "prj03_architecture_schema_groupe_bas"),
    ("T", "text", "layer3 à fc", "prj03_architecture_schema_groupe_haut"),
    ("T", "p", "NOTA : schéma de principe", "prj03_architecture_nota"),
    ("T", "h3", "resnet18 et transfer learning", "prj03_architecture_resnet_titre"),
    ("M", "p", "Un resnet18 pré-entraîné", "prj03_architecture_resnet_texte"),
    ("M", "li", "<strong>Phase 1, extraction</strong>", "prj03_architecture_phase1"),
    ("M", "li", "<strong>Phase 2, fine-tuning</strong>", "prj03_architecture_phase2"),
    ("T", "th", "=Groupe", "prj03_architecture_groupes_th_groupe"),
    ("T", "th", "=Blocs", "prj03_architecture_groupes_th_blocs"),
    ("T", "th", "=Raison", "prj03_architecture_groupes_th_raison"),
    ("T", "td", "=Bas", "prj03_architecture_groupes_bas"),
    ("T", "td", "Bords et textures", "prj03_architecture_groupes_raison_bas"),
    ("T", "td", "=Haut", "prj03_architecture_groupes_haut"),
    ("T", "td", "Les formes complexes", "prj03_architecture_groupes_raison_haut"),
    ("T", "p", "Un lr fort partout", "prj03_architecture_groupes_explication"),

    # ---- PRJ-03 : Entraînement ----
    ("T", "p", "PRJ-03 · ENTRAÎNEMENT", "prj03_entrainement_ref"),
    ("T", "h3", "Protocole", "prj03_entrainement_protocole_titre"),
    ("T", "p", "Tous les choix", "prj03_entrainement_protocole_texte"),
    ("T", "h3", "Les trois runs retenus", "prj03_entrainement_runs_titre"),
    ("T", "th", "=Run", "prj03_entrainement_runs_th_run"),
    ("T", "th", "=Réglages", "prj03_entrainement_runs_th_reglages"),
    ("T", "th", "=Macro-F1 val", "prj03_entrainement_runs_th_macro_f1"),
    ("T", "th", "=Accuracy val", "prj03_entrainement_runs_th_accuracy"),
    ("T", "th", "=Rappel le plus faible", "prj03_entrainement_runs_th_rappel"),
    ("T", "td", "Baseline CNN, 50 epochs", "prj03_entrainement_runs_baseline_nom"),
    ("T", "td", "AdamW lr 1e-3, cosinus", "prj03_entrainement_runs_baseline_reglages"),
    ("T", "td", "=0,916 (meningioma)", "prj03_entrainement_runs_baseline_rappel"),
    ("T", "td", "=resnet18, phase 1", "prj03_entrainement_runs_phase1_nom"),
    ("T", "td", "Tête seule", "prj03_entrainement_runs_phase1_reglages"),
    ("T", "td", "=0,660 (meningioma)", "prj03_entrainement_runs_phase1_rappel"),
    ("T", "td", "=resnet18, fine-tuning", "prj03_entrainement_runs_finetune_nom"),
    ("T", "td", "Tout dégelé", "prj03_entrainement_runs_finetune_reglages"),
    ("T", "td", "=0,974 (meningioma)", "prj03_entrainement_runs_finetune_rappel"),
    ("M", "li", "<strong>Baseline</strong>", "prj03_entrainement_baseline_detail"),
    ("M", "li", "<strong>Phase 1</strong>", "prj03_entrainement_phase1_detail"),
    ("M", "li", "<strong>Fine-tuning</strong>", "prj03_entrainement_finetuning_detail"),
    ("M", "p", "Le fine-tuning gagne", "prj03_entrainement_conclusion"),
    img_entry('src="img/prj-03/courbes_resnet18.webp"', "prj03_entrainement_figure_alt", "prj03_entrainement_figure_src"),
    ("T", "figcaption", "Courbes de la phase 1", "prj03_entrainement_figure_legende"),

    # ---- PRJ-03 : Résultats ----
    ("T", "p", "PRJ-03 · RÉSULTATS", "prj03_resultats_ref"),
    ("T", "p", "LIMITE CONNUE", "prj03_resultats_limite_titre"),
    ("M", "p", "<strong>Le modèle classe 72 tumeurs", "prj03_resultats_limite_1"),
    ("M", "p", "<strong>Il se trompe avec assurance", "prj03_resultats_limite_2"),
    ("M", "p", "<strong>Cause probable", "prj03_resultats_limite_3"),
    ("M", "p", "<strong>Pourquoi la validation", "prj03_resultats_limite_4"),
    ("M", "p", "<strong>Choix assumé", "prj03_resultats_limite_5"),
    ("T", "h3", "Évaluation finale, une seule fois", "prj03_resultats_evaluation_titre"),
    ("M", "p", "Le modèle livré est", "prj03_resultats_evaluation_texte"),
    ("T", "th", "=Métrique", "prj03_resultats_th_metrique"),
    ("T", "th", "=Test (1 384 images)", "prj03_resultats_th_test"),
    ("T", "th", "=Validation (656 images)", "prj03_resultats_th_validation"),
    ("T", "td", "=Accuracy", "prj03_resultats_tableau_accuracy"),
    ("T", "td", "=Macro-F1", "prj03_resultats_tableau_macro_f1"),
    ("T", "td", "=Rappel glioma", "prj03_resultats_tableau_rappel_glioma"),
    ("T", "td", "=Rappel meningioma", "prj03_resultats_tableau_rappel_meningioma"),
    ("T", "td", "=Rappel notumor", "prj03_resultats_tableau_rappel_notumor"),
    ("T", "td", "=Rappel pituitary", "prj03_resultats_tableau_rappel_pituitary"),
    ("T", "td", "=Précision notumor", "prj03_resultats_tableau_precision_notumor"),
    ("T", "td", "=Sensibilité (tumeur)", "prj03_resultats_tableau_sensibilite"),
    ("T", "td", "=Spécificité", "prj03_resultats_tableau_specificite"),
    ("T", "td", "=ECE (après T = 1,245)", "prj03_resultats_tableau_ece"),
    ("T", "h3", "Matrice de confusion du test", "prj03_resultats_matrice_titre"),
    img_entry('src="img/prj-03/confusion_test_resnet18_finetune.webp"', "prj03_resultats_matrice_alt", "prj03_resultats_matrice_src"),
    ("T", "figcaption", "Matrice de confusion sur le test", "prj03_resultats_matrice_legende"),
    ("T", "h3", "Intervalles de confiance et lecture binaire", "prj03_resultats_intervalles_titre"),
    ("T", "p", "Intervalles à 95 %", "prj03_resultats_intervalles_intro"),
    ("T", "li", "accuracy : [0,916", "prj03_resultats_ic_accuracy"),
    ("T", "li", "macro-F1 : [0,908", "prj03_resultats_ic_macro_f1"),
    ("T", "li", "sensibilité : [0,924", "prj03_resultats_ic_sensibilite"),
    ("T", "li", "spécificité : [1,000", "prj03_resultats_ic_specificite"),
    ("T", "p", "En lecture binaire", "prj03_resultats_binaire_texte"),

    # ---- PRJ-03 : Interprétabilité ----
    ("T", "p", "PRJ-03 · INTERPRÉTABILITÉ", "prj03_interpretabilite_ref"),
    ("T", "h3", "Où le modèle regarde-t-il ?", "prj03_interpretabilite_titre"),
    ("M", "p", "Grad-CAM pondère", "prj03_interpretabilite_gradcam_texte"),
    img_entry('src="img/prj-03/gradcam_correctes.webp"', "prj03_interpretabilite_correctes_alt", "prj03_interpretabilite_correctes_src"),
    ("T", "figcaption", "Grad-CAM sur des images de validation", "prj03_interpretabilite_correctes_legende"),
    img_entry('src="img/prj-03/gradcam_erreurs.webp"', "prj03_interpretabilite_erreurs_alt", "prj03_interpretabilite_erreurs_src"),
    ("T", "figcaption", "Grad-CAM sur les erreurs", "prj03_interpretabilite_erreurs_legende"),
    img_entry('src="img/prj-03/erreurs_resnet18_ft.webp"', "prj03_interpretabilite_erreurs8_alt", "prj03_interpretabilite_erreurs8_src"),
    ("T", "figcaption", "Les 8 erreurs de validation", "prj03_interpretabilite_erreurs8_legende"),
    ("T", "p", "Ces cartes sont calculées", "prj03_interpretabilite_cartes_limite"),
    ("T", "h3", "Calibration", "prj03_interpretabilite_calibration_titre"),
    ("T", "p", "Un modèle bien calibré", "prj03_interpretabilite_calibration_texte"),
    img_entry('src="img/prj-03/calibration_resnet18_ft.webp"', "prj03_interpretabilite_calibration_alt", "prj03_interpretabilite_calibration_src"),
    ("T", "figcaption", "Diagramme de fiabilité", "prj03_interpretabilite_calibration_legende"),
    ("T", "p", "En validation, presque toutes", "prj03_interpretabilite_calibration_validation"),
    ("T", "h3", "Seuil de doute", "prj03_interpretabilite_seuil_titre"),
    ("T", "p", "Sous un seuil de confiance", "prj03_interpretabilite_seuil_texte"),
    img_entry('src="img/prj-03/seuil_doute_resnet18_ft.webp"', "prj03_interpretabilite_seuil_alt", "prj03_interpretabilite_seuil_src"),
    ("T", "figcaption", "Accuracy couverte", "prj03_interpretabilite_seuil_legende"),
    ("M", "li", "<strong>Validation</strong>", "prj03_interpretabilite_seuil_validation"),
    ("M", "li", "<strong>Test</strong>", "prj03_interpretabilite_seuil_test"),
    ("T", "p", "Il reste donc 34 tumeurs", "prj03_interpretabilite_seuil_reste"),

    # ---- PRJ-03 : Démo ----
    ("T", "p", "Démonstration pédagogique", "prj03_demo_bandeau"),
    ("T", "p", "PL-03 · DÉMONSTRATION", "prj03_demo_planche_surtitre"),
    ("T", "h3", "Classer une IRM dans votre navigateur", "prj03_demo_titre"),
    ("T", "p", "Déposez une coupe IRM", "prj03_demo_intro"),
    ("T", "p", "1 · CHOISIR UNE IMAGE", "prj03_demo_etape1"),
    ("T", "p", "Déposez une image PNG ou JPEG ici", "prj03_demo_depot_texte"),
    ("W", "Choisir un fichier", "prj03_demo_bouton_fichier"),
    ("A", "ul", 'id="demo-galerie"', {"aria-label": "prj03_demo_galerie_aria"}),
    ("T", "p", "2 · IRM PRÉTRAITÉE", "prj03_demo_etape2"),
    ("A", "canvas", 'id="demo-canvas-irm"', {"aria-label": "prj03_demo_canvas_irm_aria"}),
    ("W", "Carte d'activation (CAM)", "prj03_demo_cam_actif"),
    ("W", "Opacité", "prj03_demo_opacite"),
    ("W", "Classe expliquée", "prj03_demo_classe_expliquee"),
    ("T", "p", "3 · RÉSULTAT", "prj03_demo_etape3"),
    ("W", "AVIS HUMAIN REQUIS", "prj03_demo_tampon_avis"),
    ("A", "div", 'id="demo-barres"', {"aria-label": "prj03_demo_barres_aria"}),
    ("T", "p", "Sur le test officiel", "prj03_demo_rappel_1"),
    ("M", "p", "Une réponse « pas de tumeur »", "prj03_demo_rappel_2"),
    ("M", "p", "Jeu de données : Brain Tumor MRI Dataset", "prj03_demo_attribution"),

    # ---- PRJ-03 : Journal ----
    ("T", "p", "PRJ-03 · JOURNAL", "prj03_journal_ref"),
    ("T", "time", "09.12", "prj03_journal_d01_date"),
    ("T", "strong", "Tout convertir en niveaux de gris", "prj03_journal_d01_titre"),
    ("M", "p", "Décision :</span> toutes les images", "prj03_journal_d01_decision"),
    ("M", "p", "Pourquoi :</span> le jeu mélange", "prj03_journal_d01_pourquoi"),

    ("T", "time", "09.12", "prj03_journal_d02_date"),
    ("T", "strong", "Entrée en 224 × 224, recadrage puis padding", "prj03_journal_d02_titre"),
    ("M", "p", "Décision :</span> recadrer les bordures", "prj03_journal_d02_decision"),
    ("M", "p", "Pourquoi :</span> 224 est la taille", "prj03_journal_d02_pourquoi"),
    ("M", "p", "Effet :</span> 78 %", "prj03_journal_d02_effet"),

    ("T", "time", "09.12", "prj03_journal_d03_date"),
    ("T", "strong", "Retirer les doublons exacts avant le découpage", "prj03_journal_d03_titre"),
    ("M", "p", "Décision :</span> les copies exactes", "prj03_journal_d03_decision"),
    ("M", "p", "Pourquoi :</span> si des copies tombaient", "prj03_journal_d03_pourquoi"),
    ("M", "p", "Effet :</span> 187 copies", "prj03_journal_d03_effet"),

    ("T", "time", "09.12", "prj03_journal_d04_date"),
    ("T", "strong", "Biais de source", "prj03_journal_d04_titre"),
    ("M", "p", "Décision :</span> même recadrage", "prj03_journal_d04_decision"),
    ("M", "p", "Pourquoi :</span> la classe", "prj03_journal_d04_pourquoi"),
    ("M", "p", "Effet :</span> taille médiane", "prj03_journal_d04_effet"),
    ("T", "span", "=à surveiller", "prj03_journal_d04_surveiller"),
    ("T", "span", "Confirmé au test", "prj03_journal_d04_confirme"),

    ("T", "time", "09.12", "prj03_journal_d05_date"),
    ("T", "strong", "Retirer les quasi-doublons", "prj03_journal_d05_titre"),
    ("M", "p", "Décision :</span> groupes repérés", "prj03_journal_d05_decision"),
    ("M", "p", "Pourquoi :</span> ce sont des variantes", "prj03_journal_d05_pourquoi"),
    ("M", "p", "Effet :</span> 1 441 images", "prj03_journal_d05_effet"),

    ("T", "time", "09.12", "prj03_journal_d06_date"),
    ("T", "strong", "Découpage final et poids de classe", "prj03_journal_d06_titre"),
    ("M", "p", "Décision :</span> validation = 15 %", "prj03_journal_d06_decision"),
    ("M", "p", "Pourquoi :</span> <code>notumor</code> ne fait plus", "prj03_journal_d06_pourquoi"),
    ("M", "p", "Effet :</span> train 3 717", "prj03_journal_d06_effet"),

    ("T", "time", "10.12", "prj03_journal_d07_date"),
    ("T", "strong", "Entraîner sur Kaggle (GPU T4)", "prj03_journal_d07_titre"),
    ("M", "p", "Décision :</span> entraînement sur Kaggle", "prj03_journal_d07_decision"),
    ("M", "p", "Pourquoi :</span> le portable", "prj03_journal_d07_pourquoi"),
    ("M", "p", "Effet :</span> environ 18 s", "prj03_journal_d07_effet"),

    ("T", "time", "10.12", "prj03_journal_d08_date"),
    ("T", "strong", "Baseline : un CNN de zéro", "prj03_journal_d08_titre"),
    ("M", "p", "Décision :</span> CNN à 5 blocs", "prj03_journal_d08_decision"),
    ("M", "p", "Pourquoi :</span> à 30 epochs", "prj03_journal_d08_pourquoi"),
    ("M", "p", "Effet :</span> macro-F1 val 0,937", "prj03_journal_d08_effet"),

    ("T", "time", "11.12", "prj03_journal_d09_date"),
    ("T", "strong", "resnet18 en deux phases", "prj03_journal_d09_titre"),
    ("M", "p", "Décision :</span> resnet18 ImageNet", "prj03_journal_d09_decision"),
    ("M", "p", "Pourquoi :</span> les couches basses", "prj03_journal_d09_pourquoi"),
    ("M", "p", "Effet :</span> macro-F1 val 0,832", "prj03_journal_d09_effet"),

    ("T", "time", "11.12", "prj03_journal_d10_date"),
    ("T", "strong", "Calibration et seuil de doute", "prj03_journal_d10_titre"),
    ("M", "p", "Décision :</span> temperature scaling", "prj03_journal_d10_decision"),
    ("M", "p", "Pourquoi :</span> 0,94 est le point", "prj03_journal_d10_pourquoi"),
    ("M", "p", "Effet :</span> ECE 0,0035", "prj03_journal_d10_effet"),

    ("T", "time", "11.12", "prj03_journal_d11_date"),
    ("T", "strong", "Évaluation finale sur le test", "prj03_journal_d11_titre"),
    ("M", "p", "Décision :</span> évaluation unique", "prj03_journal_d11_decision"),
    ("M", "p", "Pourquoi :</span> la validation, tirée", "prj03_journal_d11_pourquoi"),
    ("M", "p", "Effet :</span> macro-F1 val 0,988", "prj03_journal_d11_effet"),

    ("T", "time", "11.12", "prj03_journal_d12_date"),
    ("T", "strong", "Documenter la limite, pas de v2", "prj03_journal_d12_titre"),
    ("M", "p", "Décision :</span> documenter la limite", "prj03_journal_d12_decision"),
    ("M", "p", "Pourquoi :</span> corriger après", "prj03_journal_d12_pourquoi"),
    ("M", "p", "Effet :</span> resnet18_ft livré", "prj03_journal_d12_effet"),
    ("T", "span", "Décision finale", "prj03_journal_d12_tampon_final"),
]


def run():
    html = SRC.read_text(encoding="utf-8")
    for e in ENTRIES:
        kind = e[0]
        if kind == "T":
            html = apply_elem(html, "T", e[1], e[2], e[3])
        elif kind == "M":
            html = apply_elem(html, "M", e[1], e[2], e[3])
        elif kind == "W":
            html = apply_wrap(html, e[1], e[2])
        elif kind == "A":
            html = apply_attrs(html, e[1], e[2], e[3])
        else:
            sys.exit("type inconnu " + kind)
    return html


JS_VALUES = {
    # mnist.js
    "js_mnist_etat_chargement": "Modèle en chargement…",
    "js_mnist_etat_pret": "Modèle prêt : dessinez un chiffre.",
    "js_mnist_erreur_indisponible": "Modèle indisponible : {message}",
    "js_mnist_erreur_prediction": "Erreur pendant la prédiction : {message}",
    "js_mnist_erreur_ort_absent": "onnxruntime-web introuvable (CDN jsDelivr inaccessible)",
    "js_mnist_erreur_fichier_absent": "fichier absent : {url} (HTTP {statut})",
    "js_mnist_erreur_non_charge": "modèle non chargé",
    # irm.js
    "js_irm_erreur_ort_absent": "onnxruntime-web introuvable (CDN jsDelivr inaccessible)",
    "js_irm_erreur_telechargement_inaccessible": "{nom} inaccessible : {url} ({message})",
    "js_irm_erreur_telechargement_introuvable": "{nom} introuvable : {url} (HTTP {statut})",
    "js_irm_nom_modele": "modèle",
    "js_irm_nom_poids_fc": "poids de la couche finale",
    "js_irm_erreur_config_inaccessible": "configuration inaccessible : {url} ({message})",
    "js_irm_erreur_config_introuvable": "configuration introuvable : {url} (HTTP {statut})",
    "js_irm_erreur_poids_invalides": "poids de la couche finale invalides : {recu} octets au lieu de {attendu}",
    "js_irm_erreur_session": "création de la session impossible : {message}",
    "js_irm_erreur_non_charge": "modèle non chargé : appelez IRM.charger d'abord",
    # demo_irm.js
    "js_demo_progression_aria": "Téléchargement du modèle",
    "js_demo_telechargement_total": "Téléchargement du modèle : {recu} sur {total} ({pourcentage} %)",
    "js_demo_telechargement_seul": "Téléchargement du modèle : {recu}",
    "js_demo_format_mo": "{valeur} Mo",
    "js_demo_pourcent_faible": "< 0,1 %",
    "js_demo_galerie_chargement": "Chargement de la galerie…",
    "js_demo_erreur_galerie_introuvable": "galerie introuvable (HTTP {statut})",
    "js_demo_galerie_vide": "La galerie est vide.",
    "js_demo_galerie_indisponible": "Galerie indisponible ({erreur}). Vous pouvez tout de même déposer une image. ",
    "js_demo_bouton_reessayer": "Réessayer",
    "js_demo_vignette_aria": "Exemple {numero}, vraie classe : {classe}{suffixe_echec}",
    "js_demo_suffixe_echec": ", cas d'échec connu",
    "js_demo_tag_echec": "CAS D'ÉCHEC CONNU",
    "js_demo_etat_lecture_exemple": "Lecture de l'exemple…",
    "js_demo_erreur_exemple_introuvable": "exemple introuvable (HTTP {statut})",
    "js_demo_erreur_format": "Format non supporté : choisissez une image PNG ou JPEG.",
    "js_demo_erreur_scripts": "scripts de la démo introuvables",
    "js_demo_etat_telechargement_modele": "Téléchargement du modèle…",
    "js_demo_etat_calcul": "Calcul en cours…",
    "js_demo_erreur_prefixe_fichier": "Impossible de lire l'image : ",
    "js_demo_erreur_prefixe_modele": "Le modèle n'a pas pu être chargé : ",
    "js_demo_erreur_prefixe_image": "Fichier illisible ou image inattendue : ",
    "js_demo_erreur_prefixe_calcul": "Le calcul a échoué : ",
    "js_demo_erreur_inconnue": "erreur inconnue",
    "js_demo_option_predite": "{classe} (prédite)",
    "js_demo_confiance": "confiance {valeur}",
    "js_demo_vraie_classe": "Vraie classe : {classe}",
    "js_demo_echec_explication": "Cet exemple fait partie des erreurs du modèle : une tumeur est classée comme saine.",
    "js_demo_echec_suite": "Il illustre la limite documentée dans l'{lien}, il n'est pas là par hasard.",
    "js_demo_echec_lien": "intercalaire Résultats",
    "js_demo_note_fichier": "Ce modèle n'a vu que des coupes 2D de ce jeu de données et échoue sur des images d'autres sources, d'autres appareils ou d'autres formats. Le résultat sur votre image n'a aucune valeur médicale.",
    "js_demo_libelle_glioma": "Gliome",
    "js_demo_libelle_meningioma": "Méningiome",
    "js_demo_libelle_notumor": "Pas de tumeur",
    "js_demo_libelle_pituitary": "Tumeur hypophysaire",
    # bureau.js
    "js_bureau_cartouche_titre": "Titre",
    "js_bureau_cartouche_num": "N°",
    "js_bureau_cartouche_echelle": "Échelle",
    "js_bureau_cartouche_dessine": "Dessiné",
    "js_bureau_cartouche_folio": "Folio",
}


def main():
    html = run()
    DST.write_text(html, encoding="utf-8", newline="\n")
    for k, v in JS_VALUES.items():
        add_value(k, v)
    FR.parent.mkdir(parents=True, exist_ok=True)
    FR.write_text(json.dumps(dict(sorted(values.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    html_keys = [k for k in values if not k.startswith("js_")]
    print("entrees DOM/attributs :", len(html_keys), "| cles JS :", len(JS_VALUES), "| total fr.json :", len(values))


if __name__ == "__main__":
    main()
