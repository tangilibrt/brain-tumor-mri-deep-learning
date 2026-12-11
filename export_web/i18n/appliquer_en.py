# -*- coding: utf-8 -*-
"""Ecrit l'anglais (i18n/en.json) directement dans index.html pour chaque element marque.

- data-i18n       : texte de l'element (echappe)
- data-i18n-html  : HTML interieur
- data-i18n-attr  : "attr:cle;attr:cle"
- data-i18n-src   : src de l'image
- <html lang="en">, balises Open Graph ajoutees si absentes.
Le script est idempotent. Option --verifier : controle seul, sans ecriture.
"""
import html as hlib
import json
import pathlib
import re
import sys

PORTFOLIO = pathlib.Path(r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io")
INDEX = PORTFOLIO / "index.html"
EN = json.loads((PORTFOLIO / "i18n" / "en.json").read_text(encoding="utf-8"))
VOID = {"img", "input", "br", "meta", "link", "hr", "col", "source", "wbr", "path", "rect", "polygon", "line", "stop", "use", "circle"}
TAG = re.compile(r'<!--.*?-->|<(/?)([a-zA-Z][^\s/>]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)>', re.S)


def echapper_texte(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def echapper_attr(t):
    return t.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def attr_re(nom):
    return re.compile(r'(\s)' + re.escape(nom) + r'\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


def lire_attr(attrs, nom):
    m = attr_re(nom).search(attrs)
    if not m:
        return None
    return hlib.unescape(m.group(2) if m.group(2) is not None else m.group(3))


def poser_attr(attrs, nom, valeur):
    nouveau = '%s="%s"' % (nom, echapper_attr(valeur))
    m = attr_re(nom).search(attrs)
    if m:
        return attrs[:m.start()] + m.group(1) + nouveau + attrs[m.end():]
    return attrs.rstrip() + " " + nouveau if not attrs.rstrip().endswith("/") else attrs.rstrip()[:-1] + " " + nouveau + "/"


def jetons(src):
    out = []
    for m in TAG.finditer(src):
        if m.group(0).startswith("<!--"):
            continue
        out.append({"deb": m.start(), "fin": m.end(), "ferme": bool(m.group(1)), "nom": m.group(2).lower(),
                    "attrs": m.group(3), "auto": m.group(3).rstrip().endswith("/")})
    return out


def fermeture(jt, i):
    nom = jt[i]["nom"]
    prof = 0
    for j in range(i, len(jt)):
        t = jt[j]
        if t["nom"] != nom or nom in VOID or t["auto"]:
            continue
        prof += -1 if t["ferme"] else 1
        if prof == 0:
            return j
    raise ValueError("balise non fermee : " + nom)


def attendus(attrs):
    """Retourne la liste (attribut, cle) de data-i18n-attr."""
    brut = lire_attr(attrs, "data-i18n-attr")
    if not brut:
        return []
    return [tuple(p.split(":", 1)) for p in brut.split(";") if ":" in p]


def transformer(src):
    jt = jetons(src)
    ops = []  # (debut, fin, texte)
    manques = []
    for i, t in enumerate(jt):
        if t["ferme"]:
            continue
        a = t["attrs"]
        nouveau_attrs = a
        cle_txt = lire_attr(a, "data-i18n")
        cle_html = lire_attr(a, "data-i18n-html")
        for attr, cle in attendus(a):
            if cle not in EN:
                manques.append(cle)
                continue
            nouveau_attrs = poser_attr(nouveau_attrs, attr, EN[cle])
        cle_src = lire_attr(a, "data-i18n-src")
        if cle_src:
            if cle_src not in EN:
                manques.append(cle_src)
            else:
                nouveau_attrs = poser_attr(nouveau_attrs, "src", EN[cle_src])
        if nouveau_attrs != a:
            brut = src[t["deb"]:t["fin"]]
            ops.append((t["deb"], t["fin"], brut.replace(a, nouveau_attrs, 1)))
        for cle, est_html in ((cle_txt, False), (cle_html, True)):
            if not cle:
                continue
            if cle not in EN:
                manques.append(cle)
                continue
            j = fermeture(jt, i)
            deb, fin = t["fin"], jt[j]["deb"]
            texte = EN[cle] if est_html else echapper_texte(EN[cle])
            if not est_html and "<" in src[deb:fin]:
                raise ValueError("data-i18n sur un element qui contient du balisage : " + cle)
            ops.append((deb, fin, texte))
    if manques:
        raise KeyError("cles absentes de en.json : %s" % sorted(set(manques)))
    ops.sort()
    for (d1, f1, _), (d2, f2, _) in zip(ops, ops[1:]):
        if d2 < f1:
            raise ValueError("remplacements imbriques en %d" % d2)
    out, pos = [], 0
    for d, f, tx in ops:
        out.append(src[pos:d])
        out.append(tx)
        pos = f
    out.append(src[pos:])
    return "".join(out)


def meta_og(src):
    if 'property="og:title"' in src:
        return src
    bloc = (
        '<meta property="og:title" content="%s" data-i18n-attr="content:meta_titre">\n'
        '<meta property="og:description" content="%s" data-i18n-attr="content:meta_description">\n'
        '<meta property="og:locale" content="en_GB">\n'
        '<meta property="og:locale:alternate" content="fr_FR">\n'
    ) % (echapper_attr(EN["meta_titre"]), echapper_attr(EN["meta_description"]))
    ancre = re.search(r'<meta name="description"[^>]*>\n', src)
    return src[:ancre.end()] + bloc + src[ancre.end():]


def main():
    src = INDEX.read_text(encoding="utf-8")
    assert "\r" not in src
    nv = src
    nv = re.sub(r'<html lang="[a-z]+">', '<html lang="en">', nv, count=1)
    nv = meta_og(nv)
    # textes pilotes par le JS (hors marquage) : etat initial du modele PRJ-01
    nv = nv.replace('data-etat="chargement" role="status">Modèle en chargement…</p>',
                    'data-etat="chargement" role="status">%s</p>' % echapper_texte(EN["js_mnist_etat_chargement"]))
    nv = transformer(nv)
    if "--verifier" not in sys.argv:
        INDEX.write_text(nv, encoding="utf-8", newline="")
    # verification : chaque element marque contient exactement la valeur de en.json
    jt = jetons(nv)
    erreurs, n = [], 0
    for i, t in enumerate(jt):
        if t["ferme"]:
            continue
        a = t["attrs"]
        for nom, est_html in (("data-i18n", False), ("data-i18n-html", True)):
            cle = lire_attr(a, nom)
            if not cle:
                continue
            j = fermeture(jt, i)
            interieur = nv[t["fin"]:jt[j]["deb"]]
            ok = (interieur == EN[cle]) if est_html else (hlib.unescape(interieur) == EN[cle])
            n += 1
            if not ok:
                erreurs.append((nom, cle, interieur[:80]))
        for attr, cle in attendus(a):
            n += 1
            if lire_attr(a, attr) != EN[cle]:
                erreurs.append((attr, cle, lire_attr(a, attr)))
        cs = lire_attr(a, "data-i18n-src")
        if cs:
            n += 1
            if lire_attr(a, "src") != EN[cs]:
                erreurs.append(("src", cs, lire_attr(a, "src")))
    print("controles : %d, ecarts : %d" % (n, len(erreurs)))
    for e in erreurs[:20]:
        print("  ", e)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
