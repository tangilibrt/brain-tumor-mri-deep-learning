from playwright.sync_api import sync_playwright
import re
src=open(r"C:/Users/tangu/PycharmProjects/brain-tumor-mri-deep-learning/export_web/i18n/controle_i18n.py",encoding="utf-8").read()
det=re.search(r'DETECTEUR = r"""(.*?)"""',src,re.S).group(1)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.goto("http://127.0.0.1:8123/?lang=fr"); pg.wait_for_timeout(1500)
    print("fr detecte:",len(pg.evaluate(det)))
    b.close()
