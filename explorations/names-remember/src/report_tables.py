"""Tables of the report that are made from result files: report/letters.tex and report/words.tex."""
import json

import pandas as pd

import lexicon
from atlas_data import SHOWN
from common import RESULTS, ROOT

# what the strings are, for readers without Irish; meanings from the glossary of the Placenames Database
GLOSS = {"LIS": "lios, ringfort", "RATH": "ráth, ringfort", "CASHEL": "caiseal, stone fort", "CAHER": "cathair, stone fort",
         "KIL": "cill, church", "EMPLE": "teampall, church", "TEMPLE": "teampall, church", "CHU": "church", "GLEB": "glebe, church land", "LEBE": "glebe",
         "TOWNP": "town parks", "PARKS": "town parks", "TOWN": "town", "DONA": "domhnach, church", "ABBEY": "abbey", "ABB": "abbey", "RIA": "friar", "TOBER": "tobar, well",
         "WELL": "well", "CASTL": "castle", "MOAT": "móta, earthwork", "DUN": "dún, fort", "DEM": "demesne", "CARN": "carn, cairn",
         "LOUGH": "loch, lake", "MIL": "mill", "INI": "inis, island", "ISLAN": "island", "EAD": "mead(ow), head"}
SHOW = 4


def times(r):
    return f"$\\times${r:.0f}" if r >= 9.95 else f"$\\times${r:.1f}"


def letters():
    d = json.loads((RESULTS / "learned_words.json").read_text())
    rows, none = [], []
    plural = {"megalithic tomb": "megalithic tombs", "standing stone": "standing stones", "barrow or mound": "barrows and mounds"}
    for kind, v in d.items():
        if not v["more"]:
            none.append(plural[kind]); continue
        c = [f"{x['string'].strip('^')} {times(x['ratio'])} ({GLOSS[x['string'].strip('^')]})" for x in v["more"][:SHOW]]
        rows.append(f"{kind[0].upper() + kind[1:]} & {'; '.join(c)} \\\\")
    text = ("\\begin{table}[t]\n\\centering\\small\n\\begin{tabular}{@{}>{\\raggedright}p{3.6cm}>{\\raggedright\\arraybackslash}p{11.2cm}@{}}\n\\toprule\n"
            "Monument & Letter strings that go with more of them than expected \\\\\n\\midrule\n" + "\n".join(rows) +
            "\n\\bottomrule\n\\end{tabular}\n\\caption{Letter strings in English spellings of townland names that go with each kind of monument, found without a dictionary. "
            "The factor is the number of townlands with the string and the monument, divided by the number expected. In brackets, added by me afterwards: what the string is. "
            f"At most {SHOW} strings are shown per monument, in the order found. Nothing passed the threshold for {', '.join(none[:-1])} or {none[-1]}.}}\n\\label{{tab:letters}}\n\\end{{table}}\n")
    (ROOT / "report" / "letters.tex").write_text(text)


def words():
    """Appendix: the words of the matching test and how many of the five readers got each right."""
    h = RESULTS / "h5.json"
    if not h.exists():
        return
    right = json.loads(h.read_text())["real"]["times_right"]
    m = pd.read_csv(RESULTS / "word_signatures.csv", index_col=0).index
    cell = lambda w: f"{SHOWN.get(w, w)} & {lexicon.WORDS[w][1]} & {right[w]}"
    order = sorted(m, key=lambda w: (-right[w], w))
    n = -(-len(order) // 3)
    lines = [" & ".join(cell(order[i + k * n]) if i + k * n < len(order) else " & & " for k in range(3)) + " \\\\" for i in range(n)]
    (ROOT / "report" / "words.tex").write_text(
        "\\begin{tabular}{@{}llr@{\\hskip 1.6em}llr@{\\hskip 1.6em}llr@{}}\n\\toprule\n" + " & ".join(["Word & Meaning & Right"] * 3) + " \\\\\n\\midrule\n"
        + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")


if __name__ == "__main__":
    letters(); words()
    print("tables written")
