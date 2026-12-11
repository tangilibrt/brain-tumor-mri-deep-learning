# -*- coding: utf-8 -*-
from editeur import editer
R = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io/js/"
editer(R + "irm.js", [
("""        reject(new Error('onnxruntime-web introuvable (CDN jsDelivr inaccessible)'));""",
 """        reject(new Error(global.I18N.t('js_irm_erreur_ort_absent')));"""),
("""      throw new Error(nom + ' inaccessible : ' + url + ' (' + e.message + ')');""",
 """      throw new Error(global.I18N.t('js_irm_erreur_telechargement_inaccessible', { nom: nom, url: url, message: e.message }));"""),
("""      throw new Error(nom + ' introuvable : ' + url + ' (HTTP ' + reponse.status + ')');""",
 """      throw new Error(global.I18N.t('js_irm_erreur_telechargement_introuvable', { nom: nom, url: url, statut: reponse.status }));"""),
("""    if (typeof ort === 'undefined') {
      throw new Error('onnxruntime-web introuvable (CDN jsDelivr inaccessible)');
    }""", """    if (typeof ort === 'undefined') {
      throw new Error(global.I18N.t('js_irm_erreur_ort_absent'));
    }"""),
("""      throw new Error('configuration inaccessible : ' + urlJson + ' (' + e.message + ')');""",
 """      throw new Error(global.I18N.t('js_irm_erreur_config_inaccessible', { url: urlJson, message: e.message }));"""),
("""      throw new Error('configuration introuvable : ' + urlJson + ' (HTTP ' + reponse.status + ')');""",
 """      throw new Error(global.I18N.t('js_irm_erreur_config_introuvable', { url: urlJson, statut: reponse.status }));"""),
("""'modèle');""", """global.I18N.t('js_irm_nom_modele'));"""),
("""null, 'poids de la couche finale');""", """null, global.I18N.t('js_irm_nom_poids_fc'));"""),
("""      throw new Error('poids de la couche finale invalides : ' + brut.length + ' octets au lieu de ' + attendu * 4);""",
 """      throw new Error(global.I18N.t('js_irm_erreur_poids_invalides', { recu: brut.length, attendu: attendu * 4 }));"""),
("""      throw new Error('création de la session impossible : ' + e.message);""",
 """      throw new Error(global.I18N.t('js_irm_erreur_session', { message: e.message }));"""),
("""    if (!session) throw new Error('modèle non chargé : appelez IRM.charger d\\'abord');""",
 """    if (!session) throw new Error(global.I18N.t('js_irm_erreur_non_charge'));"""),
])
