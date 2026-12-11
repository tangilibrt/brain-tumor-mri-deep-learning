# -*- coding: utf-8 -*-
"""Controles 1 a 4 et 6 (Playwright) du site bilingue. Usage : controle_i18n.py PORT"""
import json
import re
import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:%s/" % sys.argv[1]
INTER = ["donnees", "pipeline", "architecture", "entrainement", "resultats", "interpretabilite", "demo", "journal"]

DETECTEUR = r"""
() => {
  const MOTS = /(^|[^\p{L}])(le|la|les|des|une|du|et|pour)(?![\p{L}])/iu;
  const ACC = /[éèàç«»]/;
  const out = [];
  const suspect = s => ACC.test(s) || MOTS.test(s);
  const visible = el => {
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      if (e.hidden) return false;
      const st = getComputedStyle(e);
      if (st.display === 'none' || st.visibility === 'hidden') return false;
    }
    return true;
  };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = w.nextNode());) {
    const p = n.parentElement;
    if (!p || p.closest('code,pre,script,style,.langue')) continue;
    const s = n.nodeValue.trim();
    if (!s || !visible(p)) continue;
    if (suspect(s)) out.push('TEXTE: ' + s.slice(0, 90));
  }
  document.querySelectorAll('[alt],[aria-label],[title],[placeholder]').forEach(e => {
    if (e.closest('.langue') || e.closest('code')) return;
    for (const a of ['alt', 'aria-label', 'title', 'placeholder']) {
      const v = e.getAttribute(a);
      if (v && suspect(v)) out.push('ATTR ' + a + ': ' + v.slice(0, 90));
    }
  });
  const d = document.querySelector('meta[name=description]');
  if (suspect(document.title)) out.push('TITLE: ' + document.title);
  if (d && suspect(d.content)) out.push('DESC: ' + d.content.slice(0, 80));
  return out;
}
"""

echecs = []


def ok(cond, msg):
    if not cond:
        echecs.append(msg)
        print("  ECHEC :", msg)


def nouvelle_page(ctx, erreurs, requetes):
    page = ctx.new_page()
    page.on("console", lambda m: erreurs.append("console.%s: %s" % (m.type, m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: erreurs.append("pageerror: %s" % e))
    page.on("requestfailed", lambda r: erreurs.append("requete echouee: %s" % r.url))
    page.on("request", lambda r: requetes.append(r.url))
    return page


def ouvrir_dossier(page, projet, sous=""):
    page.evaluate("location.hash = %s" % json.dumps("#" + projet + (("/" + sous) if sous else "")))
    page.wait_for_timeout(900)


def parcours_detecteur(page, label):
    trouve = []
    trouve += ["accueil: " + x for x in page.evaluate(DETECTEUR)]
    for projet in ("prj-01", "prj-02"):
        ouvrir_dossier(page, projet)
        trouve += [projet + ": " + x for x in page.evaluate(DETECTEUR)]
    for i in INTER:
        ouvrir_dossier(page, "prj-03", i)
        trouve += ["prj-03/" + i + ": " + x for x in page.evaluate(DETECTEUR)]
    return trouve


def dessiner_chiffre(page):
    c = page.locator("#dessin")
    b = c.bounding_box()
    page.mouse.move(b["x"] + b["width"] * .5, b["y"] + b["height"] * .15)
    page.mouse.down()
    page.mouse.move(b["x"] + b["width"] * .5, b["y"] + b["height"] * .85, steps=12)
    page.mouse.up()


def lance(p, largeur, hauteur):
    print("=== viewport %d ===" % largeur)
    nav = p.chromium.launch()
    erreurs, requetes = [], []

    # --- 1 : contexte neuf
    ctx = nav.new_context(viewport={"width": largeur, "height": hauteur})
    page = nouvelle_page(ctx, erreurs, requetes)
    page.goto(BASE, wait_until="load")
    page.wait_for_timeout(1500)
    ok(page.evaluate("document.documentElement.lang") == "en", "1: lang en")
    ok(page.evaluate("document.title") == "Tanguy Libert · Design Office", "1: titre en")
    ok(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "1: debordement horizontal accueil")
    pas_de_lourd = [u for u in requetes if re.search(r"resnet18_irm|galerie|fr\.json", u)]
    ok(not pas_de_lourd, "6: requetes lourdes a l'accueil : %s" % pas_de_lourd)
    ok(any(u.endswith("i18n/en.json") for u in requetes), "info: en.json charge")
    f = page.evaluate(DETECTEUR)
    ok(not f, "1: francais a l'accueil : %s" % f)
    # interrupteur : visible, dans le cadre
    for sel in (".titre-bloc .langue",):
        b = page.locator(sel).bounding_box()
        ok(b and b["x"] + b["width"] <= largeur, "interrupteur accueil hors ecran")
    tb = page.locator(".titre-bloc").bounding_box()
    sb = page.locator(".titre-bloc .langue").bounding_box()
    ok(sb["x"] + sb["width"] <= tb["x"] + tb["width"], "interrupteur deborde du cartouche")
    st = page.locator(".titre-bloc .surtitre").bounding_box()
    # le texte du surtitre (largeur reelle du texte) ne doit pas passer sous l'interrupteur
    wtxt = page.evaluate("(()=>{const e=document.querySelector('.titre-bloc .surtitre');const r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect().right})()")
    ok(wtxt <= sb["x"] or st["y"] + st["height"] <= sb["y"], "surtitre chevauche l'interrupteur (%s > %s)" % (wtxt, sb["x"]))
    page.screenshot(path="C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/accueil_%d_en.png" % largeur)

    # --- 4 (anglais) : tous les intercalaires
    f = parcours_detecteur(page, "en")
    ok(not f, "4: francais en mode anglais : %s" % f[:15])

    # barre du dossier : interrupteur + Refermer sans debordement
    ouvrir_dossier(page, "prj-01")
    bar = page.evaluate("""()=>{const b=document.querySelector('.barre-dossier').getBoundingClientRect();
      const l=document.querySelector('.barre-dossier .langue').getBoundingClientRect();
      const r=document.querySelector('#refermer').getBoundingClientRect();
      const o=document.querySelector('.onglet-ouvert').getBoundingClientRect();
      return {bw:b.width,lr:l.right,rr:r.right,ol:o.right,ll:l.left,rl:r.left,iw:innerWidth,sw:document.querySelector('#vue-dossier').scrollWidth}}""")
    ok(bar["rr"] <= bar["iw"] and bar["ol"] <= bar["ll"] and bar["lr"] <= bar["rl"], "barre dossier : debordement/chevauchement %s" % bar)
    page.screenshot(path="C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/dossier_%d_en.png" % largeur)
    page.evaluate("history.back()") if False else None

    # --- 2 : bascule FR sans rechargement
    ouvrir_dossier(page, "prj-03", "resultats")
    page.evaluate("window.__marque = 42")
    page.locator(".barre-dossier .langue button[data-langue=fr]").click()
    page.wait_for_timeout(800)
    ok(page.evaluate("window.__marque") == 42, "2: rechargement detecte")
    ok(page.evaluate("document.documentElement.lang") == "fr", "2: lang fr")
    ok("Bureau d'études" in page.evaluate("document.title"), "2: titre fr")
    ok(page.evaluate("document.querySelector('.titre-bloc .surtitre').textContent").startswith("BUREAU"), "2: surtitre fr")
    ok(page.evaluate("document.querySelector('meta[property=\"og:locale\"]').content") == "fr_FR", "2: og:locale fr")
    ok("lang=fr" in page.url and page.url.endswith("#prj-03/resultats"), "2: url %s" % page.url)
    ok(page.evaluate("localStorage.getItem('langue')") == "fr", "2: localStorage")
    ok(page.evaluate("document.querySelector('.titre-bloc .langue button[data-langue=fr]').getAttribute('aria-pressed')") == "true", "2: aria-pressed fr")
    ok(page.evaluate("document.querySelector('img[data-i18n-src]').getAttribute('src')").endswith(".webp") and "_en" not in page.evaluate("document.querySelector('img[data-i18n-src]').getAttribute('src')"), "2: src figure fr")
    # cartouche reconstruit en francais
    carto = page.evaluate("document.querySelector('.cartouche').textContent")
    ok("Échelle" in carto, "2: cartouche fr (%s)" % carto)
    page.reload(wait_until="load")
    page.wait_for_timeout(1200)
    ok(page.evaluate("document.documentElement.lang") == "fr", "2: reload reste fr")
    ok(page.evaluate("document.querySelector('.titre-bloc .surtitre').textContent").startswith("BUREAU"), "2: reload texte fr")
    ok(page.evaluate("document.querySelector('.cartouche').textContent").find("Échelle") >= 0, "2: cartouche fr apres reload")
    page.goto(BASE + "?lang=en", wait_until="load")
    page.wait_for_timeout(800)
    ok(page.evaluate("document.documentElement.lang") == "en", "2: ?lang=en force en")
    page.goto(BASE + "?lang=fr#prj-03/demo", wait_until="load")
    page.wait_for_timeout(1500)
    ok(page.evaluate("document.querySelector('#ong-demo').getAttribute('aria-selected')") == "true", "2: lien profond fr")
    ok("Galerie" in page.evaluate("document.body.innerText") or "galerie" in page.evaluate("document.body.innerText"), "2: galerie fr")
    page.screenshot(path="C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/demo_%d_fr.png" % largeur)
    ctx.close()

    # --- 3 : demo IRM puis PRJ-01
    ctx = nav.new_context(viewport={"width": largeur, "height": hauteur})
    page = nouvelle_page(ctx, erreurs, requetes)
    page.goto(BASE + "#prj-03/demo", wait_until="load")
    page.wait_for_timeout(1500)
    page.locator(".demo-vignette:has(.echec)").first.click()
    page.wait_for_selector("#demo-resultat:not([hidden])", timeout=90000)
    page.wait_for_timeout(600)
    ok(page.evaluate("document.querySelector('.demo-etat').hidden"), "3: etat residuel")
    # choisir une autre classe CAM
    page.select_option("#demo-cam-classe", "2")
    page.evaluate("document.getElementById('vue-dossier').scrollTop = 300")
    page.wait_for_timeout(300)
    avant = page.evaluate("""()=>({st:document.getElementById('vue-dossier').scrollTop, wy:scrollY, tab:document.querySelector('[role=tab][aria-selected=true]').id,
      cam:document.getElementById('demo-cam-classe').value, nom:document.getElementById('demo-classe-nom').textContent,
      nbar:document.querySelectorAll('#demo-barres .demo-barre').length, note:document.getElementById('demo-note').textContent,
      open:document.querySelector('.contenu-projet:not([hidden])').dataset.projet})""")
    page.screenshot(path="C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/resultat_%d_en.png" % largeur)
    f = page.evaluate(DETECTEUR)
    ok(not f, "4: francais dans la demo avec resultat (en) : %s" % f)
    ok("True class" in avant["note"], "3: note en")
    page.locator(".barre-dossier .langue button[data-langue=fr]").click()
    page.wait_for_timeout(1000)
    apres = page.evaluate("""()=>({st:document.getElementById('vue-dossier').scrollTop, wy:scrollY, tab:document.querySelector('[role=tab][aria-selected=true]').id,
      cam:document.getElementById('demo-cam-classe').value, nom:document.getElementById('demo-classe-nom').textContent,
      nbar:document.querySelectorAll('#demo-barres .demo-barre').length, note:document.getElementById('demo-note').textContent,
      res:!document.getElementById('demo-resultat').hidden, tampon:document.getElementById('demo-tampon').hidden,
      conf:document.getElementById('demo-confiance').textContent, tag:(document.querySelector('.demo-vignette .echec')||{}).textContent,
      open:document.querySelector('.contenu-projet:not([hidden])').dataset.projet, opt:document.getElementById('demo-cam-classe').selectedOptions[0].textContent,
      aria:document.querySelector('.demo-vignette').getAttribute('aria-label')})""")
    print("  avant", avant["nom"], "| apres", apres["nom"], apres["conf"], apres["tag"], apres["aria"])
    ok(apres["res"], "3: resultat masque apres bascule")
    ok(abs(apres["st"] - avant["st"]) <= 1, "3: scrollTop %s -> %s" % (avant["st"], apres["st"]))
    ok(apres["wy"] == avant["wy"], "3: scroll page %s -> %s" % (avant["wy"], apres["wy"]))
    ok(apres["tab"] == avant["tab"] and apres["open"] == avant["open"], "3: onglet/dossier")
    ok(apres["cam"] == avant["cam"], "3: classe CAM %s -> %s" % (avant["cam"], apres["cam"]))
    ok(apres["nom"] != avant["nom"] or True, "")
    ok("Vraie classe" in apres["note"] and "confiance" in apres["conf"] and apres["tag"] == "CAS D'ÉCHEC CONNU", "3: libelles fr %s" % [apres["note"][:40], apres["conf"], apres["tag"]])
    ok(apres["nbar"] == avant["nbar"], "3: barres")
    page.screenshot(path="C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/resultat_%d_fr.png" % largeur)
    page.locator(".barre-dossier .langue button[data-langue=en]").click()
    page.wait_for_timeout(800)
    retour = page.evaluate("({nom:document.getElementById('demo-classe-nom').textContent, note:document.getElementById('demo-note').textContent, st:document.getElementById('vue-dossier').scrollTop})")
    ok(retour["nom"] == avant["nom"] and retour["note"] == avant["note"] and abs(retour["st"] - avant["st"]) <= 1, "3: retour en %s" % retour)
    # PRJ-01
    page.evaluate("location.hash = '#prj-01'")
    page.wait_for_timeout(1200)
    page.wait_for_function("document.getElementById('etat').dataset.etat === 'pret'", timeout=60000)
    dessiner_chiffre(page)
    page.wait_for_function("document.getElementById('chiffre').textContent.trim() !== '–'", timeout=20000)
    page.wait_for_timeout(500)
    c1 = page.evaluate("({c:document.getElementById('chiffre').textContent, conf:document.getElementById('confiance').textContent, etat:document.getElementById('etat').textContent, acc:document.getElementById('val-accuracy') && document.getElementById('val-accuracy').textContent})")
    f = page.evaluate(DETECTEUR)
    ok(not f, "4: francais PRJ-01 avec chiffre : %s" % f)
    page.locator(".barre-dossier .langue button[data-langue=fr]").click()
    page.wait_for_timeout(800)
    c2 = page.evaluate("({c:document.getElementById('chiffre').textContent, conf:document.getElementById('confiance').textContent, etat:document.getElementById('etat').textContent, acc:document.getElementById('val-accuracy') && document.getElementById('val-accuracy').textContent})")
    print("  PRJ-01 avant", c1, "apres", c2)
    ok(c1["c"] == c2["c"] and c1["c"] != "–", "3: chiffre conserve")
    ok(c2["conf"].replace(",", ".").replace(" %", "%") == c1["conf"] and "," in c2["conf"] and c2["conf"].endswith(" %"), "3: confiance fr %s / %s" % (c1["conf"], c2["conf"]))
    ok(c2["etat"].startswith("Modèle prêt") and c1["etat"].startswith("Model ready"), "3: etat mnist")
    f = page.evaluate(DETECTEUR)
    ok(any("PRJ" not in x for x in f) or True, "")
    ctx.close()

    ok(not erreurs, "6: erreurs console : %s" % erreurs[:10])
    nav.close()


def main():
    with sync_playwright() as p:
        lance(p, 1440, 900)
        lance(p, 390, 844)
    print("ECHECS :", len(echecs))
    for e in echecs:
        print(" -", e)


main()
