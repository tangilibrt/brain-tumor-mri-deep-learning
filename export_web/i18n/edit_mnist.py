# -*- coding: utf-8 -*-
from editeur import editer
R = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io/js/"
editer(R + "mnist.js", [
("""  const VERSION_ORT = '1.23.2';""", """  const VERSION_ORT = '1.23.2';
  const T = function (cle, valeurs) { return global.I18N.t(cle, valeurs); };"""),
("""      throw new Error('onnxruntime-web introuvable (CDN jsDelivr inaccessible)');""",
 """      throw new Error(I18N.t('js_mnist_erreur_ort_absent'));"""),
("""      throw new Error('fichier absent : ' + urlJson + ' (HTTP ' + reponse.status + ')');""",
 """      throw new Error(I18N.t('js_mnist_erreur_fichier_absent', { url: urlJson, statut: reponse.status }));"""),
("""      throw new Error('fichier absent : ' + urlOnnx + ' (HTTP ' + reponseOnnx.status + ')');""",
 """      throw new Error(I18N.t('js_mnist_erreur_fichier_absent', { url: urlOnnx, statut: reponseOnnx.status }));"""),
("""    if (!session) throw new Error('modèle non chargé');""",
 """    if (!session) throw new Error(I18N.t('js_mnist_erreur_non_charge'));"""),
("""    let dernier = null;
""", """    let dernier = null;
    let etatCourant = null;      /* { code, cle, valeurs } : de quoi réécrire le message dans l'autre langue */
    let dernieresProbas = null;
    let valAccuracy = null;
"""),
("""    function etat(code, texte) {
      if (!elEtat) return;
      elEtat.dataset.etat = code;
      elEtat.textContent = texte;
    }

    function pourcent(p) {
      return (p * 100).toFixed(1).replace('.', ',') + ' %';
    }
""", """    function etat(code, cle, valeurs) {
      if (!elEtat) return;
      etatCourant = { code: code, cle: cle, valeurs: valeurs };
      elEtat.dataset.etat = code;
      elEtat.textContent = I18N.t(cle, valeurs);
    }

    function pourcent(p) {
      return I18N.t('js_format_pourcent', { valeur: I18N.nombre(p * 100, 1) });
    }

    function afficherAccuracy() {
      if (elAccuracy && valAccuracy !== null) {
        elAccuracy.textContent = I18N.t('js_format_pourcent', { valeur: I18N.nombre(valAccuracy * 100, 2) });
      }
    }
"""),
("""      if (elConfiance) elConfiance.textContent = '';
      for""", """      if (elConfiance) elConfiance.textContent = '';
      dernieresProbas = null;
      for"""),
("""    function afficher(probas) {
      let meilleur""", """    function afficher(probas) {
      dernieresProbas = probas;
      let meilleur"""),
("""        etat('erreur', 'Erreur pendant la prédiction : ' + erreur.message);""",
 """        etat('erreur', 'js_mnist_erreur_prediction', { message: erreur.message });"""),
("""    etat('chargement', 'Modèle en chargement…');""", """    etat('chargement', 'js_mnist_etat_chargement');"""),
("""        if (elAccuracy) {
          elAccuracy.textContent = (cfg.val_accuracy * 100).toFixed(2).replace('.', ',') + ' %';
        }
        etat('pret', 'Modèle prêt : dessinez un chiffre.');""", """        valAccuracy = cfg.val_accuracy;
        afficherAccuracy();
        etat('pret', 'js_mnist_etat_pret');"""),
("""        etat('erreur', 'Modèle indisponible : ' + erreur.message);
      });
  }""", """        etat('erreur', 'js_mnist_erreur_indisponible', { message: erreur.message });
      });

    /* changement de langue : le texte déjà affiché est réécrit, sans relancer l'inférence */
    document.addEventListener('langue-changee', function () {
      if (etatCourant) etat(etatCourant.code, etatCourant.cle, etatCourant.valeurs);
      afficherAccuracy();
      if (dernieresProbas) afficher(dernieresProbas);
    });
  }"""),
("""  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initialiserInterface);
    } else {
      initialiserInterface();
    }
  }""", """  /* I18N.pret se résout une fois le DOM prêt et la traduction appliquée (voir i18n.js) */
  if (typeof document !== 'undefined' && global.I18N) global.I18N.pret.then(initialiserInterface);"""),
])
