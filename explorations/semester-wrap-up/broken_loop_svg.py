"""Draw the ring diagram for the "Broken Feedback Loops" slides and write it into the deck.

Each slide shows the same four-segment loop (Data -> ML -> Prediction -> outcome),
with different labels. The outcome segment is black with a red burst: the decision
that stops new data from being collected (no loan, no job offer, ...).

Usage:  python3 broken_loop_svg.py
It replaces the <svg class="bl-svg"> inside each slide listed in LOOPS, in
wrap_up_lecture.html. Styling lives in the deck's CSS (classes starting with "bl-").
"""
import math
import re
from pathlib import Path

DECK = Path(__file__).with_name("wrap_up_lecture.html")

# geometry (SVG user units)
CX, CY = 260, 260
R_OUT, R_IN = 230, 112
R_MID = (R_OUT + R_IN) / 2
GAP_DEG = 3      # gap between segments
NOTCH_DEG = 7    # depth of the arrow point / notch at segment ends

# segment colours, clockwise from the left: data, ML, prediction, outcome
COLORS = {"data": "#4C63D8", "ml": "#1D3B8B", "pred": "#3EA6DE", "outcome": "#121722"}

# one entry per slide: section id -> labels
LOOPS = {
    "s-broken1": dict(center=("LOAN", "DEFAULTS"), data=("Loan payments", "&amp; defaults"),
                      pred=("Customer", "will default"), outcome=("No loan", "given"),
                      aria="Loan defaults loop: data on loan payments and defaults trains an ML model; "
                           "the model predicts the customer will default; no loan is given, so no "
                           "repayment data is collected for that customer."),
    "s-broken2": dict(center=("JOB", "HIRING"), data=("Past", "Employees"),
                      pred=("Not a", "good hire"), outcome=("No offer", "given"),
                      aria="Job hiring loop: data on past employees trains an ML model; the model "
                           "predicts the applicant is not a good hire; no offer is given, so no job "
                           "performance data is collected for that applicant."),
    "s-broken3": dict(center=("COLLEGE", "ADMISSIONS"), data=("College", "Students"),
                      pred=("Student", "will not", "succeed"), outcome=("No", "admission", "given"),
                      aria="College admissions loop: data on college students trains an ML model; the "
                           "model predicts the student will not succeed; no admission is given, so no "
                           "data is collected on how that student would have done."),
    "s-broken4": dict(center=("PRISON", "PAROLE"), data=("Past", "Prisoners"),
                      pred=("Will", "re-offend"), outcome=("Kept in", "prison"),
                      aria="Prison parole loop: data on past prisoners trains an ML model; the model "
                           "predicts the person will re-offend; they are kept in prison, so no data is "
                           "collected on whether they would have re-offended."),
}


def polar(angle_deg, r):
    a = math.radians(angle_deg)
    return CX + r * math.cos(a), CY + r * math.sin(a)


def f(pt):
    return f"{pt[0]:.1f},{pt[1]:.1f}"


def segment_path(a0, a1):
    """Annular sector from a0 to a1 degrees (clockwise on screen), pointed at a1, notched at a0."""
    o0, o1 = polar(a0, R_OUT), polar(a1 - NOTCH_DEG, R_OUT)
    tip = polar(a1, R_MID)
    i1, i0 = polar(a1 - NOTCH_DEG, R_IN), polar(a0, R_IN)
    notch = polar(a0 + NOTCH_DEG, R_MID)
    return (f"M{f(o0)} A{R_OUT},{R_OUT} 0 0 1 {f(o1)} L{f(tip)} L{f(i1)} "
            f"A{R_IN},{R_IN} 0 0 0 {f(i0)} L{f(notch)} Z")


def text_lines(lines, y0, step, cls):
    """Stack lines downward from y0."""
    return "".join(f'<text class="{cls}" y="{y0 + k * step:g}" text-anchor="middle">{t}</text>'
                   for k, t in enumerate(lines))


def centered_lines(lines, mid, step, cls):
    """Stack lines so that the block is centred on mid; three-line labels use a tighter step."""
    if len(lines) > 2:
        step = 16
    return text_lines(lines, mid - step * (len(lines) - 1) / 2, step, cls)


def make_svg(center, data, pred, outcome, aria):
    g = GAP_DEG
    spans = [("data", 135, 225), ("ml", 225, 315), ("pred", 315, 405), ("outcome", 45, 135)]
    parts = []
    for key, a0, a1 in spans:
        cls = "bl-seg bl-black" if key == "outcome" else "bl-seg"
        parts.append(f'<path class="{cls}" d="{segment_path(a0 + g, a1 - g)}" fill="{COLORS[key]}"/>')

    x, y = polar(180, R_MID)
    parts.append(
        f'<g transform="translate({x:.1f},{y:.1f})"><text class="bl-t" y="-52" text-anchor="middle">DATA</text>'
        '<g class="bl-ico-w" transform="scale(.8) translate(0,-6)"><rect x="-34" y="-36" width="68" height="64" rx="6"/>'
        '<path d="M-34,-24 H34 M-26,-30 H-14 M-34,-8 H34 M-34,8 H34 M-11,-24 V28 M11,-24 V28"/></g>'
        + text_lines(data, 44, 18, "bl-s") + "</g>")

    x, y = polar(270, R_MID)
    parts.append(
        f'<g transform="translate({x:.1f},{y:.1f})"><text class="bl-t" y="8" x="-40" text-anchor="middle">ML</text>'
        '<g class="bl-ico-w" transform="translate(22,0)">'
        '<circle cx="-16" cy="-12" r="4.5"/><circle cx="-16" cy="12" r="4.5"/><circle cx="2" cy="-20" r="4.5"/>'
        '<circle cx="2" cy="0" r="4.5"/><circle cx="2" cy="20" r="4.5"/><circle cx="20" cy="0" r="4.5"/>'
        '<path d="M-12,-12 L-2,-20 M-12,-12 L-2,0 M-12,-12 L-2,20 M-12,12 L-2,-20 M-12,12 L-2,0 '
        'M-12,12 L-2,20 M6,-20 L16,0 M6,0 L16,0 M6,20 L16,0"/></g></g>')

    x, y = polar(0, R_MID)
    parts.append(
        f'<g transform="translate({x:.1f},{y:.1f})">'
        '<text class="bl-t bl-dark" y="-46" text-anchor="middle" style="font-size:15px">PREDICTION</text>'
        '<path class="bl-bubble" d="M-42,-26 H42 a10,10 0 0 1 10,10 V18 a10,10 0 0 1 -10,10 H-12 L-26,42 '
        'L-24,28 H-42 a10,10 0 0 1 -10,-10 V-16 a10,10 0 0 1 10,-10 Z"/>'
        + centered_lines(pred, 6, 18, "bl-s bl-dark") + "</g>")

    x, y = polar(90, R_MID)
    star = []
    for i in range(24):
        r = 58 if i % 2 == 0 else 30
        a = math.radians(i * 15 - 90 + (4 if i % 4 == 1 else 0))
        star.append(f"{r * math.cos(a):.1f},{r * math.sin(a):.1f}")
    parts.append(
        f'<g transform="translate({x:.1f},{y:.1f})"><polygon class="bl-star" points="{" ".join(star)}"/>'
        + centered_lines(outcome, 6.5, 19, "bl-s bl-white bl-b") + "</g>")

    parts.append(f'<text class="bl-center" x="{CX}" y="{CY - 8}" text-anchor="middle">{center[0]}</text>'
                 f'<text class="bl-center" x="{CX}" y="{CY + 26}" text-anchor="middle">{center[1]}</text>')

    return (f'<svg class="bl-svg" viewBox="0 0 520 520" role="img" aria-label="{aria}">'
            + "".join(parts) + "</svg>")


def main():
    html = DECK.read_text()
    for section_id, labels in LOOPS.items():
        start = html.index(f'id="{section_id}"')
        end = html.index("</section>", start)
        block = html[start:end]
        new_block, n = re.subn(r'<svg class="bl-svg".*?</svg>', lambda m: make_svg(**labels), block,
                               count=1, flags=re.S)
        if n != 1:
            raise SystemExit(f"no bl-svg found in #{section_id}")
        html = html[:start] + new_block + html[end:]
    DECK.write_text(html)
    print("updated:", ", ".join(LOOPS))


if __name__ == "__main__":
    main()
