# -*- coding: utf-8 -*-
from editeur import editer
R = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io/js/"
editer(R + "demo_irm.js", [
# --- libellés de secours -> clés
("""  var LIBELLES_SECOURS = { glioma: 'Gliome', meningioma: 'Méningiome', notumor: 'Pas de tumeur', pituitary: 'Tumeur hypophysaire' };
""", ""),
("""  var initialise = false;""", """  var initialise = false;
  var etatDemo = null;         /* { type, cle, valeurs, action } : de quoi réécrire l'état dans l'autre langue */
  var progresInfo = null;      /* dernier { recu, total } du téléchargement */
  var etatGalerie = null;      /* { type: 'chargement' | 'vide' | 'indisponible', erreur } */
  var vignettes = [];          /* [{ bouton, tag, entree, numero }] */"""),
# --- utilitaires
("""  function pct(p) {
    if (p < 0.0005) return '< 0,1 %';
    return (p * 100).toFixed(1).replace('.', ',') + ' %';
  }
  function mo(n) { return (n / 1e6).toFixed(1).replace('.', ',') + ' Mo'; }
  function libelles() {
    var c = global.IRM && global.IRM.config;
    return c && c.libelles ? c.libelles : CLASSES_SECOURS.map(function (k) { return LIBELLES_SECOURS[k]; });
  }
  function classes() {""", """  function t(cle, valeurs) { return global.I18N.t(cle, valeurs); }
  function pct(p) {
    if (p < 0.0005) return t('js_demo_pourcent_faible');
    return t('js_format_pourcent', { valeur: global.I18N.nombre(p * 100, 1) });
  }
  function mo(n) { return t('js_demo_format_mo', { valeur: global.I18N.nombre(n / 1e6, 1) }); }
  /* Erreur dont le message se réécrit dans la langue courante (cle + valeurs conservées). */
  function erreurI18n(cle, valeurs) {
    var e = new Error(t(cle, valeurs));
    e.cle = cle;
    e.valeurs = valeurs;
    return e;
  }
  function texteErreur(e) {
    return e && e.cle ? t(e.cle, e.valeurs) : (e && e.message ? e.message : t('js_demo_erreur_inconnue'));
  }
  function libelleClasse(nom) {
    var cle = 'js_demo_libelle_' + nom;
    var v = t(cle);
    return v === cle ? nom : v;
  }
  function libelles() { return classes().map(libelleClasse); }
  function classes() {"""),
("""  function libelleDe(nomClasse) {
    var i = classes().indexOf(nomClasse);
    return i >= 0 ? libelles()[i] : nomClasse;
  }""", """  function libelleDe(nomClasse) { return libelleClasse(nomClasse); }"""),
# --- état
("""  function etat(type, texte, action) {
    var z = els.etat;
    vider(z);
    if (!type) { z.hidden = true; z.removeAttribute('data-etat'); return; }
    z.hidden = false;
    z.setAttribute('data-etat', type);
    z.appendChild(el('span', 'demo-etat-texte', texte));
    if (type === 'chargement') {
      var p = document.createElement('progress');
      p.id = 'demo-progression';
      p.max = 100;
      p.setAttribute('aria-label', 'Téléchargement du modèle');
      z.appendChild(p);
    }
    if (action) {
      var b = el('button', 'tampon', action.libelle);
      b.type = 'button';
      b.addEventListener('click', action.fn);
      z.appendChild(b);
    }
  }
  function progression(info) {
    var p = document.getElementById('demo-progression');
    var t = els.etat.querySelector('.demo-etat-texte');
    if (!p || !t) return;
    if (info.total) {
      p.max = info.total;
      p.value = info.recu;
      t.textContent = 'Téléchargement du modèle : ' + mo(info.recu) + ' sur ' + mo(info.total) +
        ' (' + Math.round(100 * info.recu / info.total) + ' %)';
    } else {
      p.removeAttribute('value');
      t.textContent = 'Téléchargement du modèle : ' + mo(info.recu);
    }
  }""", """  /* cle : clé de traduction, ou fonction qui compose le texte (préfixe + détail d'une erreur) */
  function texteEtat(e) { return typeof e.cle === 'function' ? e.cle() : t(e.cle, e.valeurs); }
  function etat(type, cle, valeurs, action) {
    var z = els.etat;
    vider(z);
    etatDemo = type ? { type: type, cle: cle, valeurs: valeurs, action: action } : null;
    if (!type) { z.hidden = true; z.removeAttribute('data-etat'); return; }
    z.hidden = false;
    z.setAttribute('data-etat', type);
    z.appendChild(el('span', 'demo-etat-texte', texteEtat(etatDemo)));
    if (type === 'chargement') {
      progresInfo = null;
      var p = document.createElement('progress');
      p.id = 'demo-progression';
      p.max = 100;
      p.setAttribute('aria-label', t('js_demo_progression_aria'));
      z.appendChild(p);
    }
    if (action) {
      var b = el('button', 'tampon', t(action.cle));
      b.type = 'button';
      b.addEventListener('click', action.fn);
      z.appendChild(b);
    }
  }
  function progression(info) {
    var p = document.getElementById('demo-progression');
    var texte = els.etat.querySelector('.demo-etat-texte');
    if (!p || !texte) return;
    progresInfo = info;
    if (info.total) {
      p.max = info.total;
      p.value = info.recu;
      texte.textContent = t('js_demo_telechargement_total', {
        recu: mo(info.recu), total: mo(info.total), pourcentage: global.I18N.nombre(100 * info.recu / info.total, 0)
      });
    } else {
      p.removeAttribute('value');
      texte.textContent = t('js_demo_telechargement_seul', { recu: mo(info.recu) });
    }
  }
  /* Réécrit l'état affiché (message d'erreur, progression) dans la langue courante. */
  function rendreEtat() {
    var z = els.etat;
    if (!etatDemo || z.hidden) return;
    var texte = z.querySelector('.demo-etat-texte');
    if (texte) texte.textContent = texteEtat(etatDemo);
    var p = document.getElementById('demo-progression');
    if (p) p.setAttribute('aria-label', t('js_demo_progression_aria'));
    if (etatDemo.type === 'chargement' && progresInfo) progression(progresInfo);
    var b = z.querySelector('button.tampon');
    if (b && etatDemo.action) b.textContent = t(etatDemo.action.cle);
  }"""),
# --- galerie
("""    var ul = els.galerie;
    vider(ul);
    ul.appendChild(el('li', 'demo-galerie-vide', 'Chargement de la galerie…'));
    fetch(DOSSIER_GALERIE + 'galerie.json').then(function (r) {
      if (!r.ok) throw new Error('galerie introuvable (HTTP ' + r.status + ')');
      return r.json();
    }).then(function (liste) {
      var entrees = liste.slice(0, NB_VIGNETTES).map(adapterEntree);
      vider(ul);
      entrees.forEach(function (e, i) {""", """    var ul = els.galerie;
    vider(ul);
    vignettes = [];
    etatGalerie = { type: 'chargement' };
    rendreGalerieVide();
    fetch(DOSSIER_GALERIE + 'galerie.json').then(function (r) {
      if (!r.ok) throw erreurI18n('js_demo_erreur_galerie_introuvable', { statut: r.status });
      return r.json();
    }).then(function (liste) {
      var entrees = liste.slice(0, NB_VIGNETTES).map(adapterEntree);
      vider(ul);
      etatGalerie = null;
      entrees.forEach(function (e, i) {"""),
("""        b.setAttribute('aria-label', 'Exemple ' + (i + 1) + ', vraie classe : ' + libelleDe(e.vraieClasse) +
          (e.echec ? ', cas d\\'échec connu' : ''));
""", ""),
("""          var tag = el('span', 'echec', 'CAS D\\'ÉCHEC CONNU');
          tag.setAttribute('aria-hidden', 'true');
          b.appendChild(tag);
        }""", """          tag = el('span', 'echec');
          tag.setAttribute('aria-hidden', 'true');
          b.appendChild(tag);
        }
        vignettes.push({ bouton: b, tag: tag, entree: e, numero: i + 1 });"""),
("""        var img = document.createElement('img');
        img.src = DOSSIER_GALERIE + e.fichier;""", """        var tag = null;
        var img = document.createElement('img');
        img.src = DOSSIER_GALERIE + e.fichier;"""),
("""      if (!entrees.length) ul.appendChild(el('li', 'demo-galerie-vide', 'La galerie est vide.'));
    }).catch(function (err) {
      vider(ul);
      var li = el('li', 'demo-galerie-vide', 'Galerie indisponible (' + err.message + '). Vous pouvez tout de même déposer une image. ');
      var b = el('button', 'tampon', 'Réessayer');
      b.type = 'button';
      b.addEventListener('click', chargerGalerie);
      li.appendChild(b);
      ul.appendChild(li);
    });
  }""", """      majVignettes();
      if (!entrees.length) { etatGalerie = { type: 'vide' }; rendreGalerieVide(); }
    }).catch(function (err) {
      vider(ul);
      vignettes = [];
      etatGalerie = { type: 'indisponible', erreur: err };
      rendreGalerieVide();
    });
  }
  /* Ligne d'information de la galerie (chargement, vide, indisponible), dans la langue courante. */
  function rendreGalerieVide() {
    var ul = els.galerie;
    if (!etatGalerie) return;
    vider(ul);
    if (etatGalerie.type === 'chargement') {
      ul.appendChild(el('li', 'demo-galerie-vide', t('js_demo_galerie_chargement')));
    } else if (etatGalerie.type === 'vide') {
      ul.appendChild(el('li', 'demo-galerie-vide', t('js_demo_galerie_vide')));
    } else {
      var li = el('li', 'demo-galerie-vide', t('js_demo_galerie_indisponible', { erreur: texteErreur(etatGalerie.erreur) }));
      var b = el('button', 'tampon', t('js_demo_bouton_reessayer'));
      b.type = 'button';
      b.addEventListener('click', chargerGalerie);
      li.appendChild(b);
      ul.appendChild(li);
    }
  }
  /* Libellés accessibles et étiquettes des vignettes, dans la langue courante. */
  function majVignettes() {
    vignettes.forEach(function (v) {
      v.bouton.setAttribute('aria-label', t('js_demo_vignette_aria', {
        numero: v.numero,
        classe: libelleDe(v.entree.vraieClasse),
        suffixe_echec: v.entree.echec ? t('js_demo_suffixe_echec') : ''
      }));
      if (v.tag) v.tag.textContent = t('js_demo_tag_echec');
    });
  }"""),
# --- analyser
("""        etat('calcul', 'Lecture de l\\'exemple…');
        var rep = await fetch(DOSSIER_GALERIE + source.entree.fichier);
        if (!rep.ok) throw new Error('exemple introuvable (HTTP ' + rep.status + ')');""",
 """        etat('calcul', 'js_demo_etat_lecture_exemple');
        var rep = await fetch(DOSSIER_GALERIE + source.entree.fichier);
        if (!rep.ok) throw erreurI18n('js_demo_erreur_exemple_introuvable', { statut: rep.status });"""),
("""          etat('erreur', 'Format non supporté : choisissez une image PNG ou JPEG.');""",
 """          etat('erreur', 'js_demo_erreur_format');"""),
("""      if (!global.IRM || !global.PretraitementIRM) throw new Error('scripts de la démo introuvables');
      if (!global.IRM.config) etat('chargement', 'Téléchargement du modèle…');""",
 """      if (!global.IRM || !global.PretraitementIRM) throw erreurI18n('js_demo_erreur_scripts');
      if (!global.IRM.config) etat('chargement', 'js_demo_etat_telechargement_modele');"""),
("""      etat('calcul', 'Calcul en cours…');""", """      etat('calcul', 'js_demo_etat_calcul');"""),
("""      var msg = {
        fichier: 'Impossible de lire l\\'image : ',
        modele: 'Le modèle n\\'a pas pu être chargé : ',
        image: 'Fichier illisible ou image inattendue : ',
        calcul: 'Le calcul a échoué : '
      }[etape] + (err && err.message ? err.message : 'erreur inconnue');
      etat('erreur', msg, { libelle: 'Réessayer', fn: reprise });""",
 """      /* préfixe selon l'étape, puis détail : les deux se réécrivent si la langue change */
      etat('erreur', function () { return t('js_demo_erreur_prefixe_' + etape) + texteErreur(err); }, null,
        { cle: 'js_demo_bouton_reessayer', fn: reprise });"""),
])
