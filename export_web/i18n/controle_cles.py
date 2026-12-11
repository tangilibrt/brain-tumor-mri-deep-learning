import json, re, pathlib
P = pathlib.Path(r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io")
fr = json.loads((P / "i18n/fr.json").read_text(encoding="utf-8"))
en = json.loads((P / "i18n/en.json").read_text(encoding="utf-8"))
print("fr xor en", set(fr) ^ set(en), len(fr), len(en))
used = set()
h = (P / "index.html").read_text(encoding="utf-8")
used |= set(re.findall(r'data-i18n(?:-html|-src)?="([^"]+)"', h))
for v in re.findall(r'data-i18n-attr="([^"]+)"', h):
    used |= {p.split(":", 1)[1] for p in v.split(";")}
for f in ["mnist", "irm", "demo_irm", "bureau", "i18n"]:
    s = (P / ("js/%s.js" % f)).read_text(encoding="utf-8")
    used |= set(re.findall(r"""['"](js_[a-z0-9_]+)['"]""", s))
used |= {"js_demo_libelle_" + c for c in ["glioma", "meningioma", "notumor", "pituitary"]}
used |= {"js_demo_erreur_prefixe_" + e for e in ["fichier", "modele", "image", "calcul"]}
print("manquantes", sorted(used - set(en)))
print("orphelines", sorted(set(en) - used))
d = 0
fichiers = list(P.glob("index.html")) + list(P.glob("css/*")) + list(P.glob("js/*.js")) + list(P.glob("i18n/*")) + [P / "README.md"]
for f in fichiers:
    if "\u2014" in f.read_text(encoding="utf-8"):
        print("TIRET", f)
        d += 1
print("tirets", d)
