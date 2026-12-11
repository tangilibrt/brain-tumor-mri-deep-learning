# -*- coding: utf-8 -*-
"""Petit utilitaire : remplacements exacts dans un fichier en conservant ses fins de ligne."""
import pathlib
def editer(chemin, remplacements):
    p = pathlib.Path(chemin)
    brut = p.read_bytes().decode("utf-8")
    crlf = "\r\n" in brut
    s = brut.replace("\r\n", "\n")
    for a, b in remplacements:
        if s.count(a) != 1:
            raise SystemExit("motif absent ou multiple (%d) dans %s :\n%s" % (s.count(a), p.name, a))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    p.write_bytes(s.encode("utf-8"))
