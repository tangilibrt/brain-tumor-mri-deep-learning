# -*- coding: utf-8 -*-
"""Ajoute des cles aux deux JSON en conservant le style (tri, fins de ligne)."""
import json, sys
P = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io/i18n/"
NOUVELLES = {
    "interrupteur_langue_aria": ("Langue", "Language"),
    "prj03_demo_galerie_attente": ("La galerie se charge à l'ouverture de cet intercalaire.", "The gallery loads when this tab is opened."),
    "js_format_pourcent": ("{valeur} %", "{valeur}%"),
}
def maj(langue, idx):
    chemin = P + langue + ".json"
    brut = open(chemin, encoding="utf-8", newline="").read()
    eol = "\r\n" if "\r\n" in brut else "\n"
    fin = brut.endswith("\n")
    d = json.loads(brut)
    for k, v in NOUVELLES.items():
        d[k] = v[idx]
    sortie = json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True).replace("\n", eol) + (eol if fin else "")
    open(chemin, "w", encoding="utf-8", newline="").write(sortie)
maj("fr", 0); maj("en", 1)
