# -*- coding: utf-8 -*-
"""Controle S1 : la page fonctionne toujours (accueil et #prj-03/demo), sans erreur console."""
import functools
import socket
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

PORTFOLIO = r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io"


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    port = port_libre()
    handler = functools.partial(SimpleHTTPRequestHandler, directory=PORTFOLIO)
    handler.log_message = lambda *a, **k: None
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = "http://127.0.0.1:%d/" % port
    erreurs = {}
    try:
        with sync_playwright() as p:
            navigateur = p.chromium.launch()
            for chemin in ["", "#prj-03/demo"]:
                page = navigateur.new_page()
                liste = []
                page.on("console", lambda m, l=liste: l.append("console.%s: %s" % (m.type, m.text)) if m.type == "error" else None)
                page.on("pageerror", lambda e, l=liste: l.append("pageerror: %s" % e))
                page.on("requestfailed", lambda r, l=liste: l.append("requete echouee: %s" % r.url))
                page.goto(base + chemin, wait_until="load", timeout=60000)
                page.wait_for_timeout(2500)
                if chemin:
                    # ouverture du dossier PRJ-03 puis de l'intercalaire Demo
                    page.evaluate("location.hash = '#prj-03/demo'")
                    page.wait_for_timeout(2000)
                visibles = page.evaluate("""() => {
                    const ong = document.querySelector('#ong-demo');
                    const pan = document.querySelector('#pan-demo');
                    return {
                        titre: document.title,
                        tabDemo: !!ong,
                        panneauDemoVisible: pan ? !pan.hidden : null,
                        nbDossiers: document.querySelectorAll('.dossier').length,
                        nbDataI18n: document.querySelectorAll('[data-i18n]').length
                    };
                }""")
                print("page %r : %s" % (chemin or "/", visibles))
                erreurs[chemin or "/"] = liste
                page.close()
            navigateur.close()
    finally:
        srv.shutdown()
        srv.server_close()
    for k, v in erreurs.items():
        print("erreurs %s : %d" % (k, len(v)))
        for e in v:
            print("   ", e[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
