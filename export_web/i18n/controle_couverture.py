# -*- coding: utf-8 -*-
"""Contrôle S1 : couverture i18n de index.html et cohérence des clés avec fr.json."""
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

SRC = pathlib.Path(r"C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/index_avant_i18n.html")
PORTFOLIO = pathlib.Path(r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io")
DST = PORTFOLIO / "index.html"
FR = PORTFOLIO / "i18n" / "fr.json"
JS_FILES = ["mnist.js", "irm.js", "demo_irm.js", "bureau.js"]

LETTRE = r"[A-Za-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u00FF]"
WRAPS = ["ouvrez un dossier", "Refermer le dossier", "Effacer", "Choisir un fichier",
         "Carte d'activation (CAM)", "Opacité", "Classe expliquée", "AVIS HUMAIN REQUIS"]
VOID = {"img", "input", "br", "meta", "link", "hr", "col", "source", "wbr", "path", "rect", "polygon", "line", "stop", "use"}
SKIP_TEXT = {"script", "style"}
FORBIDDEN_IN_T = {"button", "input", "canvas", "svg", "img", "select", "textarea", "a", "label", "span"}
ALLOWED_IN_HTML = {"strong", "code", "em", "a", "br", "span", "time", "b"}
ATTRS_TO_CHECK = ("alt", "aria-label", "title", "placeholder")

# Exceptions autorisées (texte non traduit) : noms propres, code, sigles, nombres, unités, termes techniques.
EXCEPTIONS_RE = re.compile(
    r"^(B|Modèle en chargement…|La galerie se charge à l'ouverture de cet intercalaire\.|lr|÷ 2|Tanguy Libert|TANGUY LIBERT|T\. LIBERT|GitHub|LinkedIn|github\.com/tangilibrt|linkedin\.com/in/[\w-]+|"
    r"tangilibrt@gmail\.com|PRJ-0\d|PL-0\d|D-\d\d|Deep learning · PyTorch · ONNX|Deep learning · Transfer learning · ONNX|"
    r"Technical AI product owner & ML enjoyer|Technical AI Product Owner, Data Lab|"
    r"[\d\s×·:,.\-+/%()\[\]→←▲▼◀▶–?\"«»²°±⁻⁴=;]*|"
    r"20 × 20|28 × 28|169 450|Softmax|CNN_GAP|PPO, SAC|PyTorch|NumPy|ONNX|onnxruntime-web|JavaScript|"
    r"X 0000 · Y 0000|N/A|5:1|[0-9]+(\s*(px|Mo))?|Linear|Dropout 0,5|AdaptiveAvgPool2d\(1\), Flatten|BN ReLU|GAP|fc|avgpool|"
    r"conv1|layer[1-4]|lr 1e-[45]|logits|4 logits|256 → 4|512 → 4|224 px|7 px|"
    r"glioma|meningioma|notumor|pituitary|Entrée|"
    r"Conv 1 → 32, BatchNorm, ReLU, MaxPool 2|Conv 32 → 64, BatchNorm, ReLU, MaxPool 2|Conv 64 → 128, BatchNorm, ReLU, MaxPool 2|"
    r"Conv 128 → 256, BatchNorm, ReLU, MaxPool 2|Conv 256 → 256, BatchNorm, ReLU, MaxPool 2|AdaptiveAvgPool2d\(1\), Flatten|Dropout 0,5, Linear 256 → 4|"
    r"PISTE|CNN|RL|IRM|ECE|MLP|CAM|ONNX fp16|resnet18_ft|resnet18|1e-5|1e-4)$"
)


class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # list of (tag, attrs dict)
        self.uncovered_text = []
        self.uncovered_attr = []
        self.skip_depth = 0
        self.ids = {}

    def covered(self):
        for tag, a in self.stack:
            if "data-i18n" in a or "data-i18n-html" in a:
                return True
        return False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids[a["id"]] = tag
        if tag in SKIP_TEXT:
            self.skip_depth += 1
        if tag not in VOID:
            self.stack.append((tag, a))
        # Attributs visibles non couverts
        attr_i18n = a.get("data-i18n-attr", "")
        covered_names = {p.split(":")[0] for p in attr_i18n.split(";") if ":" in p}
        for name in ATTRS_TO_CHECK:
            if name in a and a[name] and re.search(LETTRE, a[name]) and name not in covered_names:
                if not self.covered_by_ancestor_attr(name):
                    self.uncovered_attr.append((self.getpos()[0], tag, name, a[name]))
        if tag == "meta" and a.get("name") == "description" and "content" not in covered_names:
            self.uncovered_attr.append((self.getpos()[0], tag, "content", a.get("content", "")))

    def covered_by_ancestor_attr(self, name):
        return False

    def handle_endtag(self, tag):
        if tag in SKIP_TEXT and self.skip_depth:
            self.skip_depth -= 1
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.skip_depth or not re.search(LETTRE, data):
            return
        txt = data.strip()
        if not txt:
            return
        if self.covered() or any(tg == "code" for tg, _ in self.stack):
            return
        self.uncovered_text.append((self.getpos()[0], [t for t, _ in self.stack][-1] if self.stack else "", txt))


def main():
    fr = json.loads(FR.read_text(encoding="utf-8"))
    html = DST.read_text(encoding="utf-8")
    p = Parser()
    p.feed(html)

    print("== Textes visibles non couverts ==")
    exc, bad = [], []
    for ln, tag, txt in p.uncovered_text:
        norm = re.sub(r"\s+", " ", txt).strip()
        (exc if EXCEPTIONS_RE.match(norm) else bad).append((ln, tag, norm))
    for ln, tag, t in bad:
        print("  NON COUVERT L%d <%s> : %s" % (ln, tag, t[:110]))
    print("  exceptions (liste) :", len(exc))
    for ln, tag, t in exc:
        print("    L%d <%s> %s" % (ln, tag, t[:80]))
    print("== Attributs visibles non couverts ==")
    for ln, tag, name, val in p.uncovered_attr:
        print("  L%d <%s> %s=%r" % (ln, tag, name, val[:80]))

    # Cohérence des clés
    used = {}
    for m in re.finditer(r'data-i18n(?:-html|-src)?="([^"]+)"', html):
        used.setdefault(m.group(1), 0)
        used[m.group(1)] += 1
    for m in re.finditer(r'data-i18n-attr="([^"]+)"', html):
        for pair in m.group(1).split(";"):
            used.setdefault(pair.split(":")[1], 0)
            used[pair.split(":")[1]] += 1
    dom_keys = {k for k in fr if not k.startswith("js_")}
    missing_in_fr = sorted(k for k in used if k not in fr)
    unused_in_html = sorted(k for k in dom_keys if k not in used)
    dup = sorted(k for k, n in used.items() if n > 1)
    print("== Cles ==")
    print("  cles marquees dans HTML :", len(used), "| fr.json (hors js_) :", len(dom_keys))
    print("  presentes dans HTML mais absentes de fr.json :", missing_in_fr)
    print("  presentes dans fr.json mais inutilisees (hors js_) :", unused_in_html)
    print("  cles utilisees plusieurs fois :", dup)

    # Enfants interdits sous data-i18n / data-i18n-html
    print("== Structure des elements marques ==")
    problems = []
    class Chk(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack = []
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            for t, ta in self.stack:
                if ("data-i18n" in ta) and tag not in VOID:
                    problems.append("enfant <%s> sous <%s data-i18n> (L%d)" % (tag, t, self.getpos()[0]))
                if "data-i18n-html" in ta and tag not in ALLOWED_IN_HTML and tag not in VOID:
                    problems.append("enfant <%s> sous <%s data-i18n-html> (L%d)" % (tag, t, self.getpos()[0]))
            if "data-i18n" in a or "data-i18n-html" in a:
                # id JS interdit sur element marque
                if a.get("id") and a["id"] in JS_IDS:
                    problems.append("id JS sur element marque : " + a["id"])
            if tag not in VOID:
                self.stack.append((tag, a))
        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
    JS_IDS = set()
    for f in JS_FILES:
        s = (PORTFOLIO / "js" / f).read_text(encoding="utf-8")
        JS_IDS |= set(re.findall(r"getElementById\('([^']+)'\)", s))
        JS_IDS |= set(re.findall(r'getElementById\("([^"]+)"\)', s))
        JS_IDS |= set(re.findall(r"'#([\w-]+)'", s))
    c = Chk()
    c.feed(html)
    print("  problemes :", problems if problems else "aucun")

    # Forme : balises ajoutees uniquement (attributs + span) ; le texte doit etre identique
    old = SRC.read_text(encoding="utf-8")
    # Seuls les enveloppes <span> ajoutees par S1 (texte seul) sont retirees ; les span existants restent.
    stripped = re.sub(r' data-i18n(?:-html|-src|-attr)?="[^"]*"', "", html)
    for w in WRAPS:
        stripped = stripped.replace("<span>" + w + "</span>", w)
    print("== Identite avec la source (hors attributs et span i18n) :", stripped == old)
    print("== Tiret cadratin U+2014 present :", "\u2014" in html or "\u2014" in FR.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
