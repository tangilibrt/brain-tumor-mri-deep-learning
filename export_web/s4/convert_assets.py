import json
import os
from PIL import Image, features

PROJET_DIR = r"C:\Users\tangu\PycharmProjects\brain-tumor-mri-deep-learning"
PORTFOLIO_DIR = r"C:\Users\tangu\PycharmProjects\tangilibrt.github.io"
FIG_DIR = os.path.join(PROJET_DIR, "reports", "figures")
CONTENUS = os.path.join(PROJET_DIR, "export_web", "contenus_prj03.md")
OUT_DIR = os.path.join(PORTFOLIO_DIR, "img", "prj-03")
ASSETS_JSON = os.path.join(PROJET_DIR, "export_web", "assets.json")

MAX_W = 1600
QUALITY = 85
FIGURES = [
    "calibration_resnet18_ft.png",
    "confusion_test_resnet18_finetune.png",
    "erreurs_resnet18_ft.png",
    "gradcam_correctes.png",
    "gradcam_erreurs.png",
    "seuil_doute_resnet18_ft.png",
]


def read_legends():
    """Parse the '## Légendes' table: source png -> (alt, legende)."""
    with open(CONTENUS, encoding="utf-8") as f:
        lines = f.read().splitlines()
    start = lines.index("## Légendes")
    legends = {}
    for line in lines[start + 1:]:
        line = line.strip()
        if not line.startswith("|") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 4 or cells[0] == "Fichier PNG source":
            continue
        legends[cells[0]] = {"webp": cells[1], "alt": cells[2], "legende": cells[3]}
    return legends


def to_rgb_flat(img):
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        bg.alpha_composite(rgba)
        return bg.convert("RGB")
    return img.convert("RGB")


def main():
    assert features.check("webp"), "Pillow sans support WebP"
    os.makedirs(OUT_DIR, exist_ok=True)
    legends = read_legends()

    assets = []
    total_png = 0
    total_webp = 0
    for name in FIGURES:
        src = os.path.join(FIG_DIR, name)
        webp_name = os.path.splitext(name)[0] + ".webp"
        dst = os.path.join(OUT_DIR, webp_name)

        img = Image.open(src)
        img.load()
        w, h = img.size
        img = to_rgb_flat(img)
        if w > MAX_W:
            new_h = round(h * MAX_W / w)
            img = img.resize((MAX_W, new_h), Image.LANCZOS)
            w, h = MAX_W, new_h
        img.save(dst, "WEBP", quality=QUALITY)

        # Verify re-opening
        with Image.open(dst) as chk:
            chk.load()
            assert chk.size == (w, h), f"taille inattendue {webp_name}"

        leg = legends.get(name)
        if leg is None:
            alt = "PROVISOIRE: " + os.path.splitext(name)[0].replace("_", " ")
            legende = ""
            print(f"ALERTE: {name} absent de la section Légendes, alt provisoire")
        else:
            alt = leg["alt"]
            legende = leg["legende"]

        png_bytes = os.path.getsize(src)
        webp_bytes = os.path.getsize(dst)
        total_png += png_bytes
        total_webp += webp_bytes

        assets.append({
            "fichier": "img/prj-03/" + webp_name,
            "source_png": name,
            "largeur": w,
            "hauteur": h,
            "octets_png": png_bytes,
            "octets_webp": webp_bytes,
            "alt": alt,
            "legende": legende,
        })

    with open(ASSETS_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(assets, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Validation
    with open(ASSETS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    assert len(data) == 6
    for a in data:
        assert a["largeur"] <= MAX_W
        with Image.open(os.path.join(PORTFOLIO_DIR, a["fichier"].replace("/", os.sep))) as im:
            im.verify()
    with open(ASSETS_JSON, encoding="utf-8") as f:
        assert "\u2014" not in f.read()

    print(f"PNG total: {total_png} octets")
    print(f"WebP total: {total_webp} octets")
    for a in data:
        print(a["fichier"], a["largeur"], a["hauteur"], a["octets_png"], a["octets_webp"])


if __name__ == "__main__":
    main()
