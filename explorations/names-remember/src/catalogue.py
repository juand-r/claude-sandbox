"""The private list of unrecorded rings: CSV, KML and a PDF with one card per place. Nothing here goes into git.

    python src/catalogue.py table     # private/rings.csv and private/rings.kml
    python src/catalogue.py cards N   # private/dossier.pdf: every puzzling townland, then the N best elsewhere
"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from rasterio.warp import transform
from scipy.spatial import cKDTree

import render
from common import PRIVATE
from ground import Ground
from lexicon import WORDS

KEEP = 50                      # mean rating needed to be listed
STRONG = 70
SURVEY_NAME = {"GSI": "Geological Survey 2015-17", "GSI2": "Geological Survey 2018", "WH": "Westmeath County Council 2020", "NASC": "Office of Public Works 2011",
               "OPW": "Office of Public Works 2006-07", "TII": "Transport Infrastructure Ireland 2010-11", "CORK": "Office of Public Works, Cork 2007"}
ESTATE = r"Country house|Demesne|Designed landscape|Landscape feature|tree-ring"
FORT = {"lios": "lios, ringfort", "rath": "ráth, ringfort", "cathair": "cathair, stone fort", "caiseal": "caiseal, stone fort", "dun": "dún, fort"}


def table():
    g = Ground()
    t = g.t
    v = pd.read_csv(PRIVATE / "vetted.csv")
    v = v[(v.group == "candidate") & (v.rating >= KEEP)].copy()
    k = v.townland.astype(int).values
    for a, b in (("townland_name", "ENGLISH"), ("irish_name", "GAEILGE"), ("county", "COUNTY"), ("fort_word", "word")):
        v[a] = t[b].values[k]
    v["puzzling"] = t.unexplained.values[k]
    lon, lat = transform("EPSG:2157", "EPSG:4326", v.E.tolist(), v.N.tolist())
    v["lat"], v["lon"] = np.round(lat, 6), np.round(lon, 6)
    r = g.reg.dropna(subset=["E", "N"]).reset_index(drop=True)
    d, i = cKDTree(r[["E", "N"]].values).query(v[["E", "N"]].values)
    v["nearest_record_m"], v["nearest_record"] = d.round().astype(int), (r.MONUMENT_CLASS.fillna("?") + " " + r.SMRS.fillna("")).values[i]
    e = r[r.MONUMENT_CLASS.fillna("").str.contains(ESTATE)]
    v["near_old_estate"] = cKDTree(e[["E", "N"]].values).query(v[["E", "N"]].values)[0] < 500
    v = v.sort_values(["puzzling", "rating", "score"], ascending=[False, False, False]).reset_index(drop=True)
    v["id"] = [f"NR{n + 1:04d}" for n in range(len(v))]
    v["E"], v["N"] = v.E.round().astype(int), v.N.round().astype(int)
    cols = ["id", "county", "townland_name", "irish_name", "fort_word", "puzzling", "E", "N", "lat", "lon", "diameter", "rating", "rating_low", "kind",
            "score", "found_by", "survey", "nearest_record_m", "nearest_record", "near_old_estate"]
    v[cols].rename(columns={"E": "ITM_E", "N": "ITM_N", "diameter": "diameter_m", "rating": "rater_mean", "rating_low": "rater_lowest",
                            "score": "network_score"}).round(3).to_csv(PRIVATE / "rings.csv", index=False)
    v.to_pickle(PRIVATE / "rings.pkl")
    marks = "\n".join(f"<Placemark><name>{x.id} {escape(str(x.townland_name).title())}</name><description>rating {x.rating:.0f}, about {x.diameter:.0f} m across"
                      f"{', fort in the name, none on record' if x.puzzling else ''}</description><Point><coordinates>{x.lon},{x.lat}</coordinates></Point></Placemark>" for x in v.itertuples())
    (PRIVATE / "rings.kml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Unrecorded rings, unchecked candidates</name>\n{marks}\n</Document></kml>\n')
    print(len(v), "places;", int(v.puzzling.sum()), "in puzzling townlands;", int((v.rating >= STRONG).sum()), "rated", STRONG, "or more")
    print(v.county.value_counts().head(8).to_dict(), "| near old estates", int(v.near_old_estate.sum()))


def picture(job):
    """Close view twice (tint and grey) and a wide view with the close one framed."""
    path, survey, e, n = job
    import blind_images as B
    from common import CELL
    from vet_sheets import panel_pair
    a, b = panel_pair(survey, e, n)
    side = 800
    left, top = CELL * round((e - side / 2) / CELL), CELL * round((n + side / 2) / CELL)
    im, m = B.relief(survey, left, top, side, side, "grey")
    im = np.where(m[..., None], im, B.BLANK) if im is not None else np.full((side, side, 3), B.BLANK)
    wide = Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8"))
    ImageDraw.Draw(wide).rectangle([side / 2 - 70, side / 2 - 70, side / 2 + 70, side / 2 + 70], outline=(230, 60, 20), width=4)
    s = 460
    out = Image.new("RGB", (3 * s + 16, s), "white")
    for k, p in enumerate((a, b, wide)):
        out.paste(p.resize((s, s), Image.LANCZOS), (k * (s + 8), 0))
    render.scale_bar(out, 140 / s, 50, (0, 0, 0))
    out.save(path, quality=88)


def tex(s):
    for a, b in (("\\", ""), ("&", "\\&"), ("%", "\\%"), ("#", "\\#"), ("_", "\\_")):
        s = str(s).replace(a, b)
    return s


def cards(n_other):
    v = pd.read_pickle(PRIVATE / "rings.pkl")
    p, o = v[v.puzzling], v[~v.puzzling].head(n_other)
    folder = PRIVATE / "dossier"
    folder.mkdir(exist_ok=True)
    both = pd.concat([p, o])
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(picture, [(folder / f"{x.id}.jpg", x.survey, x.E, x.N) for x in both.itertuples()], chunksize=4))

    def card(x):
        name = f"{tex(x.townland_name.title())}" + (f" ({tex(x.irish_name)})" if x.irish_name else "")
        fort = f"The name has {FORT[x.fort_word]}. " if x.fort_word else ""
        warn = "Within 500 m of an old estate: a planted ring of trees is possible. " if x.near_old_estate else ""
        return (f"\\begin{{minipage}}{{\\textwidth}}\\textbf{{\\sffamily {x.id} \\ {name}, Co. {tex(x.county.title())}}}\\\\[2pt]\n\\includegraphics[width=\\textwidth]{{{folder / (x.id + '.jpg')}}}\\\\\n"
                f"{{\\small ITM {x.E} {x.N}, latitude {x.lat:.5f}, longitude {x.lon:.5f}. About {x.diameter:.0f} m across. Raters {x.rating:.0f} (lowest {x.rating_low:.0f}); "
                f"network {'none' if np.isnan(x.score) else f'{x.score:.2f}'}. {SURVEY_NAME[x.survey]}. {fort}{warn}Nearest record: {tex(x.nearest_record)}, {x.nearest_record_m} m.}}\\end{{minipage}}\\par\\vspace{{12pt}}\n")
    text = (PRIVATE.parent / "report" / "dossier_intro.tex").read_text()
    body = "\\section{Fort in the name, none on the register}\n" + "".join(map(card, p.itertuples())) + f"\\section{{The {len(o)} best-rated rings elsewhere}}\n" + "".join(map(card, o.itertuples()))
    f = PRIVATE / "dossier.tex"
    f.write_text(text.replace("%BODY%", body))
    for _ in range(2):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", str(PRIVATE), str(f)], check=True, stdout=subprocess.DEVNULL)
    print("cards:", len(p), "+", len(o))


if __name__ == "__main__":
    table() if sys.argv[1] == "table" else cards(int(sys.argv[2]))
