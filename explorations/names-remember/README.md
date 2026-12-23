# What the names remember

Two questions about place names and the land.

1. 733 Irish townlands are named after a fort that the national monument register does not show.
   Do open laser scans show lost forts there more often than elsewhere? (No sign of it.)
2. Can a statistical rule tell what a landscape word means from the land around the places that
   carry it, having learned only from other language families? (Yes, far better than chance, in 55 languages.)

The report is `report/report.pdf`. The test plan with its dated amendments is `PREREGISTRATION.md`;
the log, including everything that went wrong, is `NOTES.md`; the stages are in `PLAN.md`.
The page is in `atlas/`.

Positions of unrecorded sites are never committed. They are in `private/`, which git ignores.

## How to run it

    python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
    ./venv/bin/python -m pytest -q tests

Every script in `src/` says at its top what it does, what it writes and how to call it. The order is:

- Names and register: `fetch_*.py`, `analyze_names.py`, `h2_checks.py`, `memory.py`, `learn_words.py`
- Laser scans: `grid.py`, `coverage.py`, `detector.py`, `run_scans.sh`, `candidates.py`
- Blind test: `blind_sample.py`, `blind_images.py`, `workflows/rate.js`, `h4_raters.py`, `h3_detector.py`, `h3_checks.py`, `h4_golf.py`
- Candidates: `vet.py`, `workflows/vet.js`, `catalogue.py`
- Word matching: `signatures.py`, `workflows/match.js`
- 55 languages: `world_lists.py`, `world_names.py`, `run_land.sh`, `world_land.py ranks`, `world_read.py`, `world_pieces.py`, `h6_checks.py`
- Report and page: `report_numbers.py`, `report_tables.py`, `figures.py`, `atlas_data.py`, `world_page.py`, `page_pictures.py`

Data are downloaded into `data/` (about 8 GB) and are not in git.
