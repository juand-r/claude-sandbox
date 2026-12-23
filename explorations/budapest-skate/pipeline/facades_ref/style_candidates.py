"""Candidate photographs for every style code: 250 px contact sheets in sheets/sty_<style>_<k>.jpg with a list.

usage: style_candidates.py [style ...]
"""
import sys

import commons as C
import pick
import sheet as S

# style -> [(category, number of pictures)]; '*name' takes n pictures from every sub-category of name
PLAN = {
    "modern30": [("*Bauhaus architecture in Budapest", 1), ("Small apartment buildings in Kárpát Street", 2),
                 ("Szent István park", 3), ("Pozsonyi út, Budapest", 4), ("Attila út (Budapest)", 5), ("Csanády utca (Budapest)", 3),
                 ("Radnóti Miklós utca, Budapest", 3), ("Pannónia utca, Budapest", 3), ("Hollán Ernő utca, Budapest", 3),
                 ("Bartók Béla út", 3), ("Mester utca 22 (Budapest)", 1), ("Szervita tér, 5 (Budapest)", 1),
                 ("Szabadság Square, 5-6 (Budapest)", 1), ("Tátra utca (Budapest 13)", 3), ("Margit körút (Budapest)", 4)],
    "socreal": [("Vajda Péter utca 4-6, Budapest (Ganz-Mávag munkás lakótelep)", 3), ("Kerepesi úti lakótelep", 4),
                ("Nagy Lajos király úti lakótelep", 4), ("József Attila lakótelep (Budapest)", 8), ("Bartók Béla út 124-126", 3),
                ('"Eight houses" on Kerepesi út', 3), ("BUTE Q building", 1), ("Nagy-Pongrác telep", 4), ("Fiumei út, 8", 1),
                ("Lágymányos", 4), ("Október huszonharmadika utca 25–35., Szerémi út 1–7.", 2), ("Október huszonharmadika utca", 3),
                ("Fehérvári út", 5), ("Dózsa György út 84/a, Budapest", 1), ("Epreserdő utca, Budapest", 2),
                ("Napfény utca, Budapest", 3), ("Pöttyös utca, Budapest", 3), ("Csengettyű utca, Budapest", 2), ("Üllői út", 4)],
    "slab60": [("Fehér Ház (Budapest)", 1), ("Gyorskocsi St., 22-24 (Budapest)", 1), ("Lottóház", 2), ("Bocskai út", 2),
               ("Szervita tér, 8 (Budapest)", 1), ("Vörösmarty tér 1 (Budapest)", 1), ("Etele út", 5), ("Tétényi út", 5),
               ("Bártfai utca, Budapest", 3), ("Kanizsai utca", 2), ("Mérnök utca", 3), ("Bimbó út", 5), ("Kelenföld", 6),
               ("Fehérvári út", 4), ("Budaörsi út (Budapest)", 3), ("Kék Golyó utca 10", 1), ("Istenhegyi út", 4),
               ("Németvölgyi út", 3), ("Törökvész út", 3), ("Szigony utca 8 (Budapest)", 1), ("Mészáros utca", 3)],
    "panel": [("Plattenbau in Budapest", 10), ("Plattenbau in Budapest District III", 8), ("Plattenbau in Békásmegyer", 8),
              ("Housing estates in Budapest District X", 6), ("Housing estates in Budapest District XIII", 6),
              ("Housing estates in Budapest District XIV", 6), ("Gazdagrét", 4), ("Faluház (Budapest)", 3),
              ("Szigony utca 10 (Budapest)", 1), ("Tömő utca 32-38 (Budapest)", 1), ("Tömő utca 48-54 (Budapest)", 1),
              ("Lajos utcai lakótelep, Óbuda", 3), ("Hévízi út 29 (Budapest)", 1), ("Csobánka tér, Budapest", 3)],
    "villa": [("*Villas in Budapest", 1), ("*Monument Villas in Budapest District XII", 1)],
    "house": [("Houses in Budapest", 6), ("Ófalu (Békásmegyer)", 6), ("Csillaghegy", 6), ("Pesthidegkút", 6), ("Rákosfalva", 5),
              ("Albertfalva", 5), ("Vernacular architecture in Budapest", 5), ("Pongráctelep", 5), ("Kelenvölgy", 5),
              ("Óbuda", 3), ("Ezüsthegy utca, Budapest", 3), ("Dózsa György utca, Békásmegyer", 3), ("Templom utca (Békásmegyer)", 3),
              ("Sashegy", 3), ("Svábhegy", 3), ("Pestújhely", 3)],
    "house2": [("Houses in Budapest", 40), ("Buildings in Budapest District XIV", 12), ("Buildings in Budapest District III", 10),
               ("Buildings in Budapest District II", 10), ("Buildings in Budapest District XI", 10), ("Buildings in Budapest District XII", 10)],
    "new_res": [("Corvin promenade (Budapest)", 5), ("Panoráma Lakópark (Zugló)", 2), ("Trendo14", 2), ("Sun Palace lakópark", 2),
                ("Marina-part", 4), ("Ferencváros", 4), ("Tompa utca (Budapest)", 3), ("Tűzoltó utca (Budapest)", 3), ("Bokréta utca, Budapest", 3),
                ("Kassák Residence", 2), ("MOM Park complex", 2), ("Balázs Béla utca, Budapest", 4), ("Lehel utca (Budapest)", 3),
                ("Taksony utca, Budapest", 2), ("Újpalotai út, Budapest", 1), ("Budapart", 4), ("Práter utca, Budapest", 4),
                ("Szigony utca, Budapest", 4), ("Páva utca, Budapest", 3), ("Angyal utca, Budapest", 3), ("Vizafogó", 4)],
    "new_office": [("*Office buildings in Budapest District XIII", 1), ("*Office buildings in Budapest District XI", 1),
                   ("*Office buildings in Budapest District IX", 1), ("*Office buildings in Budapest District V", 1),
                   ("*Office buildings in Budapest District VIII", 1)],
    "x_street": [("Street signs in Budapest", 8), ("*Street signs in Budapest", 2), ("House numbers in Budapest", 4), ("Street lights in Budapest", 10),
                 ("Advertising columns in Budapest", 6), ("Bus stops in Budapest", 6), ("Tram stops in Budapest", 6), ("Benches in Budapest", 5),
                 ("Awnings in Budapest", 6), ("Kiosks in Budapest", 6), ("Manhole covers in Budapest", 4), ("Post boxes in Budapest", 3),
                 ("Red fire hydrants in Budapest", 3), ("Telephone booths in Budapest", 3), ("Traffic bollards in Budapest", 4),
                 ("Waste containers in Budapest", 4), ("Litter bins in Budapest", 4), ("Newsstands in Budapest", 4)],
    "x_ground": [("Pavements in Budapest", 10), ("Cobblestones in Budapest", 8), ("Sett paving in Budapest", 8), ("Streets in Budapest", 8),
                 ("Sidewalks in Budapest", 8), ("Pedestrian streets in Budapest", 6), ("Graffiti in Budapest", 8), ("Murals in Budapest", 10),
                 ("Fire walls in Budapest", 6), ("Firewalls in Budapest", 6), ("Bullet holes in Budapest", 5), ("Parked automobiles in Budapest", 8),
                 ("Automobiles in Budapest", 8), ("Taxis in Budapest", 4), ("Courtyards in Budapest", 14), ("Access balconies in Budapest", 14)],
    "secession": [("*Art Nouveau architecture in Budapest", 1)],
    "baroque": [("*Baroque houses in Budapest", 1), ("*Baroque architecture in Budapest", 1), ("*Neoclassical architecture in Budapest", 1)],
    "industrial_brick": [("Brick buildings in Budapest", 8), ("Óbudai gázgyár", 6), ("Soroksári út 16, Budapest (Gizella malom)", 2),
                         ("Dreher Brewery in Budapest", 4), ("Millenáris", 4), ("Ganz–MÁVAG", 4), ("Törley pezsgőgyár", 2),
                         ("Goldberger Textile Museum", 2), ("*Industry buildings in Budapest", 2), ("*Breweries in Budapest", 2),
                         ("*Mills in Budapest", 2), ("*Vehicle depots in Budapest", 1)],
    "industrial_shed": [("*Storage buildings in Budapest", 2), ("Industry buildings in Budapest", 8), ("Industry in Budapest", 8),
                        ("Budapest District X", 8), ("*Bus depots in Budapest", 2), ("Industrial buildings in Budapest", 8)],
    "shed": [("Garages in Budapest", 10), ("*Garages in Budapest", 3)],
    "church": [(f"*Churches in Budapest District {d}", 1) for d in ("I", "II", "III", "V", "VIII", "IX", "XI", "XII", "XIII")],
    "palace": [("*Palaces in Budapest", 1), ("*Mansions in Budapest", 1)],
    "box": [("*Supermarkets in Budapest", 2), ("*Lidl supermarkets in Budapest", 1), ("*Shopping malls in Budapest", 1),
            ("Lidl supermarkets in Budapest", 6), ("Aldi supermarkets in Budapest", 4), ("Spar supermarkets in Budapest", 6),
            ("Penny Market in Budapest", 4), ("Tesco in Budapest", 4)],
    "glasshouse": [("Buildings in Füvészkert (Botanical Garden Budapest)", 6), ("*Buildings of the Budapest Zoo", 1),
                   ("*Buildings in Füvészkert (Botanical Garden Budapest)", 3)],
}


def files(cat, n):
    try:
        subs, own = C.category(cat.lstrip("*"))
    except C.requests.HTTPError as err:
        if err.response.status_code != 404:
            raise
        print("  missing:", cat, flush=True)
        return []
    if not cat.startswith("*"):
        return pick.best(own, n)
    return pick.best(own, 6) + [f for s in subs for f in files(s, n)]


def main(styles):
    for style in styles:
        names = list(dict.fromkeys(f for cat, n in PLAN[style] for f in files(cat, n)))
        (C.HERE / "sheets" / f"sty_{style}.txt").write_text("\n".join(f"{i}\t{n}" for i, n in enumerate(names)))
        for k in range(0, len(names), 64):
            items = [(C.fetch(n, 250) or C.IMG / "none.jpg", n[:-4]) for n in names[k:k + 64]]
            S.sheet(items, C.HERE / "sheets" / f"sty_{style}_{k // 64}.jpg", cols=8, cell=(246, 212), first=k)
        print(style, len(names), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(PLAN))
