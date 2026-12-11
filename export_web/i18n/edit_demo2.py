# -*- coding: utf-8 -*-
from editeur import editer
R = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io/js/"
editer(R + "demo_irm.js", [
("""    courant = { pre: pre, pred: pred, source: source };
    var noms = libelles();
    els.resultat.hidden = false;
    els.canvasIrm.getContext('2d').putImageData(pre.image224, 0, 0);

    vider(els.classeCam);
    noms.forEach(function (n, k) {
      var o = el('option', '', n + (k === pred.classe ? ' (prédite)' : ''));
      o.value = String(k);
      els.classeCam.appendChild(o);
    });
    els.classeCam.value = String(pred.classe);
    appliquerReglagesCam();
    dessinerCam();

    els.classeNom.textContent = noms[pred.classe];
    els.confiance.textContent = 'confiance ' + pct(pred.confiance);
    els.tampon.hidden = !pred.doute;
""", """    courant = { pre: pre, pred: pred, source: source };
    els.resultat.hidden = false;
    els.canvasIrm.getContext('2d').putImageData(pre.image224, 0, 0);
    rendreTextes(String(pred.classe));
    appliquerReglagesCam();
    dessinerCam();
  }

  /* Tous les textes du résultat courant (libellés, pourcentages, note) : rappelé tel quel quand la langue change,
     sans refaire l'inférence ni toucher aux canvas. choixCam : classe CAM à (re)sélectionner. */
  function rendreTextes(choixCam) {
    var source = courant.source, pred = courant.pred;
    var noms = libelles();

    vider(els.classeCam);
    noms.forEach(function (n, k) {
      var o = el('option', '', k === pred.classe ? t('js_demo_option_predite', { classe: n }) : n);
      o.value = String(k);
      els.classeCam.appendChild(o);
    });
    els.classeCam.value = choixCam;

    els.classeNom.textContent = noms[pred.classe];
    els.confiance.textContent = t('js_demo_confiance', { valeur: pct(pred.confiance) });
    els.tampon.hidden = !pred.doute;
"""),
("""      els.note.appendChild(el('p', 'vraie' + (e.echec ? ' echec' : ''), 'Vraie classe : ' + libelleDe(e.vraieClasse)));
      if (e.echec) {
        els.note.appendChild(el('p', '', 'Cet exemple fait partie des erreurs du modèle : une tumeur est classée comme saine.'));
        var p = el('p');
        p.appendChild(document.createTextNode('Il illustre la limite documentée dans l\\''));
        var a = el('a', '', 'intercalaire Résultats');
        a.href = '#prj-03/resultats';
        a.setAttribute('data-intercalaire-lien', 'resultats');
        p.appendChild(a);
        p.appendChild(document.createTextNode(', il n\\'est pas là par hasard.'));
        els.note.appendChild(p);
      }
    } else {
      els.note.appendChild(el('p', '', 'Ce modèle n\\'a vu que des coupes 2D de ce jeu de données et échoue sur des images d\\'autres sources, d\\'autres appareils ou d\\'autres formats. Le résultat sur votre image n\\'a aucune valeur médicale.'));
    }""", """      els.note.appendChild(el('p', 'vraie' + (e.echec ? ' echec' : ''), t('js_demo_vraie_classe', { classe: libelleDe(e.vraieClasse) })));
      if (e.echec) {
        els.note.appendChild(el('p', '', t('js_demo_echec_explication')));
        var p = el('p');
        /* le lien est inséré à la place de {lien} : sa position dépend de la langue */
        var morceaux = t('js_demo_echec_suite', { lien: '{lien}' }).split('{lien}');
        p.appendChild(document.createTextNode(morceaux[0]));
        var a = el('a', '', t('js_demo_echec_lien'));
        a.href = '#prj-03/resultats';
        a.setAttribute('data-intercalaire-lien', 'resultats');
        p.appendChild(a);
        p.appendChild(document.createTextNode(morceaux.slice(1).join('{lien}')));
        els.note.appendChild(p);
      }
    } else {
      els.note.appendChild(el('p', '', t('js_demo_note_fichier')));
    }"""),
("""      barres: document.getElementById('demo-barres'),""", """      barres: document.getElementById('demo-barres'),"""),
("""  document.addEventListener('intercalaire:actif', function (e) {
    if (e.detail && e.detail.projet === 'prj-03' && e.detail.id === 'demo') initialiser();
  });
""", """  /* I18N.pret : traduction appliquée avant la première construction (lien profond #prj-03/demo en français) */
  document.addEventListener('intercalaire:actif', function (e) {
    if (e.detail && e.detail.projet === 'prj-03' && e.detail.id === 'demo') global.I18N.pret.then(initialiser);
  });

  /* Changement de langue : tout ce qui est déjà affiché est réécrit (résultat, état, galerie), sans inférence. */
  document.addEventListener('langue-changee', function () {
    if (!initialise) return;
    rendreEtat();
    rendreGalerieVide();
    majVignettes();
    if (courant && !els.resultat.hidden) rendreTextes(els.classeCam.value);
  });
"""),
])
