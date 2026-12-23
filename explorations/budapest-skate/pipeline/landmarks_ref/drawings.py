"""Side view drawings of the Danube bridges, from the bridge album of the Danube Commission (2021).

Reads  the album (PDF, 72 MB, downloaded once into RAW/ref/landmarks/_cache)
Writes RAW/ref/landmarks/<key>/drawing.png: the page with the lengthwise section, map and cross-section
Needs  pdftoppm (poppler).
The page for Szabadsag hid is missing from the album: its place holds a second copy of Erzsebet hid.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import polite

ALBUM = "https://www.danubecommission.org/uploads/doc/2021/brucken_ponts_mostov_DE_FR_RU.pdf"
PAGES = {"northern_railway_bridge": 136, "arpad_bridge": 137, "margaret_bridge": 138, "chain_bridge": 139,
         "elisabeth_bridge": 140, "petofi_bridge": 142, "rakoczi_bridge": 143, "southern_railway_bridge": 144}
DPI = 200


def main():
    pdf = polite.CACHE / "danube_bridge_album_2021.pdf"
    if not pdf.exists():
        polite.CACHE.mkdir(parents=True, exist_ok=True)
        pdf.write_bytes(polite.fetch(ALBUM))
    for key, page in PAGES.items():
        folder = common.RAW / "ref" / "landmarks" / key
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(page), "-l", str(page), "-singlefile", "-png",
                        str(pdf), str(folder / "drawing")], check=True)
        print(key, "drawing.png from page", page)


if __name__ == "__main__":
    main()
