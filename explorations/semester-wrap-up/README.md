# Semester wrap-up lecture (CS 363M, Fall 2026)

The last-class deck, by Dori Litvak, edited for co-teaching with Juan Diego Rodriguez.

- `wrap_up_lecture_original.html`: the deck as received (2026-12-01), kept unchanged for comparison.
- `wrap_up_lecture.html`: the edited deck. Open it in a browser.

Edits (2026-12-01):
1. First slide: Juan Diego Rodriguez and his email added next to Dori Litvak's name.
2. Last slide: Juan Diego Rodriguez and his email added next to Dori Litvak's contact line.
3. Slide 4 rewritten as "Looking back" (label "Wrap-up"), four cards in a 2x2 grid on what the students did this
   semester (text agreed with Juan Diego), speaker notes updated to match.
4. Slide 1: background image (assets/title_background.webp, embedded). The whole image is shown at 80% of the slide
   height, with page-coloured bands above and below (and at the sides on wide screens). The title text sits
   left-aligned on the image's empty left half, and keeps light-theme colours in dark mode so it stays readable on
   the light image.
5. Slide 5 ("Four ideas in every method") replaced by "Ways of thinking about ML methods": expressivity, trainability
   and generalization (after Sohl-Dickstein, via Eric Jang's 2017 post), revealed one per step, with the polynomial
   slider kept on the right. Step 4 swaps the slider for a table comparing the semester's methods on the three
   questions. Evaluation moved out; it will get its own slide. Speaker notes rewritten to match.
6. Thursday 12/03 is "Final project Q&A" only (Exam 2 review removed) on the Schedule and "What is left" slides.
   On "What is left", the Intro to AI Safety card is replaced by an Exam 3 card.
7. New slide 12, a second "Where to go next" (label "Courses at UT"): ten UT CS courses as cards. Red border marks
   courses offered in Spring 2027 (342, 343, 371N, 376, 378 Intro to AI Safety, 349). Course titles and one-line
   descriptions follow the 2026-27 UT catalog (catalog.utexas.edu), except AI Safety, which kept the deck's wording.
8. New slide 10, "Ethical machine learning", after "Models make decisions about people": five coloured columns
   (transparency, fairness, privacy, accountability, impact), rebuilt in HTML from a lecture-capture screenshot
   Juan Diego supplied; the original image could not be found online. Text transcribed from the screenshot, with one
   typo fixed ("long-term affects" -> "long-term effects").
9. New slides 9 and 10, after "The eight techniques": "What can we do with ML?" (six examples, revealed one per
   click) and a full-slide cartoon, "Machine learn ALL THE THINGS!" (assets/ml_all_the_things.webp, embedded).
10. Removed "Models make decisions about people" (overlapped with "Ethical machine learning"; recoverable from git).
    Added "Feedback loops" after "Ethical machine learning": the user's text, a loop diagram drawn in SVG (model ->
    what people see -> what people click -> new training data -> model), and the cover of Donald MacKenzie's
    "An Engine, Not a Camera" at the bottom left (assets/engine_not_camera_cover.jpg, embedded).
11. New slide 11, right after the cartoon: only the question "Is Machine Learning All You Need?", centred, on a white
    background in both themes.
12. New "Broken Feedback Loops" slide 1 (loans), after "Feedback loops": ring diagram redrawn in SVG from the
    user's screenshot, quote on the right as given. OPEN ISSUE: the quoted figures ("nearly 8% higher", "14% more
    often") do not match the likely source, Bartlett, Morse, Stanton & Wallace, "Consumer-Lending Discrimination in
    the FinTech Era" (NBER w25943; J. Financial Economics 2022). The NBER digest reports 7.9 basis points higher
    rates for purchase mortgages and ~6% more rejections by in-person lenders, with no rejection gap for
    algorithmic lenders. Waiting for Juan Diego's decision on wording.
13. "Looking back" moved to slide 3, right after the Schedule.
14. "Broken Feedback Loops" slide 2 (hiring). The ring diagrams for these slides are now drawn by
    broken_loop_svg.py (run `python3 broken_loop_svg.py`; it rewrites the <svg class="bl-svg"> in each slide listed
    in LOOPS). Regenerating slide 1 with the script reproduced its SVG exactly. OPEN ISSUE: the PNAS quote says
    "managers"; in Reuben, Sapienza & Zingales (PNAS 2014, 111:4403) the employers were 191 undergraduates in a lab
    experiment, hiring for an arithmetic task with only the candidates' appearance to go on.
- broken_loop_svg.py: generator for the Broken Feedback Loops ring diagrams.
15. "Broken Feedback Loops" slide 3 (college admissions). The quote matches the Equality of Opportunity Project's
    2017 finding (Chetty et al., with the New York Times): 38 colleges had more students from the top 1% than from
    the bottom 60%.
16. "Broken Feedback Loops" slide 4 (prison parole). The quote paraphrases ProPublica's "Machine Bias" (Angwin et
    al., 2016) closely and accurately. Its data were COMPAS scores from pretrial decisions in Broward County, FL.
17. New slide after "Back to RideRight": the "Industrial Revolutions" infographic, full slide
    (assets/industrial_revolutions.webp, embedded). No cleaner copy was found online, so it is the user's screenshot.
18. Industrial Revolutions slide now uses the user's second screenshot, cropped to the infographic (no text cut
    off). New slide after it, "Infrastructural technological change": reindeer-herding photograph on the left
    (assets/reindeer_herding.webp), right-hand text still to come from Juan Diego.
19. New slide 21, "The future is not inevitable": the user's 20 phrases scattered like a brainstorm (shuffled with a
    fixed seed; each phrase has its own size, colour and small offset). Checked for overlaps at six screen sizes.
20. New slide 21 between the reindeer slide and the brainstorm: the cover of Cory Doctorow's "The Reverse Centaur's
    Guide to Life After AI", full slide (assets/reverse_centaur_cover.jpg, cropped to the cover, embedded).
21. New slide 6, "The Machine Learning Pipeline", after "Ways of thinking about ML methods": the user's
    "Machine Learning Counterclockwise" diagram under the title (assets/ml_counterclockwise.webp, embedded).
22. "The future is not inevitable": the 20 phrases now appear one per click, in a random order (fixed seed 2026).
