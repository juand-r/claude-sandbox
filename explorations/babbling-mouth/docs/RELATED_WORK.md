> These are working notes, kept so that every citation in the report can be checked. They were prepared by a research
> agent on 23 December 2026 and state for each source how much of it was read. File paths under `/home/user/work` point to
> data that are not in this repository; `README.md` says how to download what the programs need.

# Related work: verified notes

Prepared on 23 December 2026 for a report on a simulated human voice that learns to speak by babbling and practice, with a phone recogniser as its listener.

**How to use this file.** There is one section for each of the ten questions. Every entry has a line *Read:* that says whether I read the full text, a part, only the abstract, or a secondary source. Numbers were seen in the source itself, or in a secondary source that is named. Sentences marked "mine", "my inference", "my reading" or "recommendation" are not statements of the papers. DOIs, arXiv numbers and PMC numbers are links.

## Summary

### Has this been done before?

**The separate parts have been done. I did not find a system that puts them all together.**

- **Whole unpractised sentences through a physical vocal tract: done.** TensorTract (2023) speaks German sentences from phonemes, after learning from random simulated speech. A recogniser gets 25 to 28 % of its words wrong, against 3 to 4 % for the natural recordings. The timing came from the natural speech. A rule-based German text-to-speech system on the same simulator is older (2021).
- **Whole English sentences: done, but as copies of recordings.** TensorTract3 (2026) has a word error rate of 7.3 %, against 4.9 % for the recordings that it copies. Chen et al. (2026) have 5.3 % against 3.9 %.
- **A speech recogniser as the listener that guides learning: done, for sounds, syllables and up to 17 words.** In the best study with an open listening test, people understood 76 % of the phonemes, against 95 % for natural speech (Xu et al. 2024).
- **Not found:** random babbling, then practice judged by a recogniser, then unpractised *English sentences from text*, with vocal folds that *oscillate by themselves*. "Not found" is weaker than "new". One GitHub project ("blabber") may be close, and I have not read it (section 5.6).

### Statements that the report should avoid

1. *"Daisy Bell was sung by a simulated vocal tract."* The documents from the 1960s point to a formant synthesiser by Kelly and Gerstman on an IBM 7090. The story with the tube model and the IBM 704 appears only in later accounts (section 1).
2. *"The first sentences from a physical vocal tract."* See above.
3. *"Articulatory synthesis reaches x % word error rate"* without saying what makes the sound. In several papers it is a neural network trained on recordings (section 5.4).
4. *"The Dresden dataset contains area functions."* It does not. It contains surface meshes and transfer functions (section 4).

### Errors and conflicts in the printed sources

| Source | Printed | Use instead | Basis |
|---|---|---|---|
| Ishizaka and Flanagan 1972, running text | k2 = 8 dyn/cm | 8,000 dyn/cm (8 N/m) | A footnote on the same page; Lucero 1996 |
| Birkholz 2005, equation 3.46 | B = 800 kg/(m² s) | 8,000 kg/(m² s) | Table 3.1 of the same thesis; Birkholz and Zhang 2025 |
| Story 2005, Table IV | q1 and q2 in a scrambled order | Table II of Story et al. 2018 | My recomputation of the vowels |
| Guasch et al. 2022, author copy | m1 = 2.5 g, m2 = 0.125 g | 0.125 g and 0.025 g | All other sources |
| Damping r2 of Steinecke and Herzel 1995 | 0.02 or 0.01 g/ms | Not resolved | Two secondary sources disagree; I did not see the original |
| Vorperian et al. 2005 | 8.3 cm at 18 months in the text | About 9.4 cm, from the paper's own growth equation | My calculation |

### Data that are ready to use

| What | File | Origin and main caution |
|---|---|---|
| Dresden Vocal Tract Dataset | `/home/user/work/data/dvtd/` | CC0. Hard walls, no area functions, no stops or nasals |
| Area functions of ten English vowels, one man | `/home/user/work/data/story1996.csv` | From Story's own program, not compared with the journal tables |
| Compact vowel model for men, women and children (0, 4, 8, 12 years) | `/home/user/work/data/story/story2018_modes.csv`, `story2018_q.csv` in the same folder | Scaled from one man, not measured in children |
| Area functions of /f θ s ʃ/, one man | `/home/user/work/data/story/story2005_fricatives.csv` | The author warns that the constrictions are poorly resolved |
| Nasal tract and four sinuses | `/home/user/work/data/nasal/nasal_tract.csv`, `paranasal_sinuses.csv` in the same folder | From Birkholz 2005, who credits Dang and Honda |
| One macaque tract shape | `/home/user/work/data/macaque/fitch2016_fig1c_area_function_digitised.csv` | Read from a figure by me |
| Three-mass vocal fold program (Matlab) | `/home/user/work/data/letalker/` | Free to use as a starting point, with credit |

### Reading status

- **Read in full: 44.** Among them are all the papers on which the answer to question 5 rests.
- **Read in part: 31.** The parts are named at most entries.
- **Abstract only: 28.** Nothing beyond the abstract is reported from these, unless another source is named.
- **Second-hand: 1.** A GitHub README, read through a tool that summarises pages.
- **Wanted but not read:** listed in Appendix B. The most important ones are the 1962 paper of Kelly and Lochbaum, the 2026 paper on flow losses and the GitHub project "blabber".

Web pages, record sleeves and program code are cited where they are used and are not counted here.

## 1. Kelly and Lochbaum (1962) and the Bell Labs "Daisy Bell"

**Short answer.** Two different Bell Labs programs are usually merged into one story. Kelly and *Lochbaum* published a tube model of the vocal tract in 1962. Kelly and *Gerstman* presented a formant synthesiser in 1961. The documents from the 1960s that I could read connect the song with the formant synthesiser. Later accounts connect it with the tube model. **The report should not state as a fact that "Daisy Bell" was sung by a simulated vocal tract.**

### 1.1 The tube model

Kelly, J. L., Jr., Lochbaum, C. C. (1962). Speech synthesis. *Proceedings of the Fourth International Congress on Acoustics*, Copenhagen, September 1962, paper G42, 1–4. A paper with the same title is also in the *Proceedings of the Stockholm Speech Communication Seminar*, RIT Stockholm, September 1962, paper F7. One of the two is reprinted in Flanagan and Rabiner (eds, 1973), *Speech Synthesis*, 127–130; my sources disagree on which one.
*Read: secondary sources only. I did not find the paper itself.*

- Flanagan, Allen and Hasegawa-Johnson (*Speech Analysis Synthesis and Perception*, third edition, 2008 draft, [PDF](https://users.utcluj.ro/~elupu/Curs/upload/Cursuri/Analiza,_sinteza_si_recunosterea_semnalului_vocal/Speech-book.pdf); *read in part*) call it a "phoneme-driven vocal-tract synthesizer". They describe it as one of the first digital transmission-line synthesisers, programmed in terms of the reflection coefficients at the junctions of cylindrical tubes.
- Julius O. Smith III ([Stanford CCRMA](https://ccrma.stanford.edu/~jos/pasp/Singing_Kelly_Lochbaum_Vocal_Tract.html)) describes it as a sampled travelling-wave model, in today's words a digital waveguide.

This is the ancestor of any simulation that passes waves between tube sections.

### 1.2 The formant synthesiser

Kelly, J. L., Jr., Gerstman, L. J. (1961). An Artificial Talker Driven from a Phonetic Input. *Journal of the Acoustical Society of America* 33(6, supplement), 835. DOI [10.1121/1.1936801](https://doi.org/10.1121/1.1936801).
*Read: in full. The publication is only a meeting abstract; I read its text in OpenAlex.*

The names of phonemes, punched on cards, go into an IBM 7090. One part of the program turns them into nine control signals: buzz intensity, hiss intensity, pitch, and the centre frequencies and bandwidths of three formants. The other part simulates "a more or less conventional resonance synthesizer of the tandem variety". This is a chain of resonators and not a tube model. The abstract does not mention singing.

The matching patent (Gerstman, L. J., Kelly, J. L., Jr., *Synthesis of speech from code signals*, US 3,158,685, filed 4 May 1961, granted 24 November 1964, [PDF](https://patentimages.storage.googleapis.com/7e/16/e8/e75ec845654267/US3158685.pdf); *read in part*) lists the same nine quantities.

### 1.3 Who made the computer sing: what each source says

| Source | Written | Voice made by | Accompaniment | Machine | Kind of synthesiser |
|---|---|---|---|---|---|
| Back cover of *Music from Mathematics*, Decca DL 9103 ([scan](http://archive.computerhistory.org/resources/access/still-image/2010/02/102651540.03.02.lg.jpg)) | 1962 | Nobody named | "arranged by M. V. Mathews" | IBM 7090 | Not stated |
| Sleeve of the Bell Labs record "He Saw the Cat" ([transcription](https://archive.org/details/HeeSawDhuhKaet)) | 1963 | Nobody named | "another computer" | Not named | Phoneme names on cards, rules, **nine control signals** |
| P. B. Denes (Bell Labs), "On line computing in speech research", 5th International Congress on Acoustics, Liège, September 1965 ([scan](https://archive.computerhistory.org/resources/access/text/2022/07/102641843-05-01-acc.pdf)) | 1965 | **Kelly and Gerstman** | Not mentioned | IBM 7090 | Synthesis by rule; cites Kelly and Gerstman (1961) |
| Max Mathews, e-mail of 28 March 2011, quoted on a [blog](https://the60sat50.blogspot.com/2012/01/undated-music-from-mathematics.html) | 2011 | **Kelly and Lochbaum**, "with a singing voice synthesis program they wrote" | Himself, later, with his Music 3 program | Not mentioned | Not stated |
| Library of Congress, National Recording Registry ([essay by C. O'Dell](https://www.loc.gov/static/programs/national-recording-preservation-board/documents/DaisyBell.pdf)) | After 2009 | Kelly and Lochbaum | Mathews | IBM 704 | Not stated |
| J. O. Smith (as above) | Web book | Kelly and Lochbaum, with Mathews | Mathews | IBM 704 | Tube model, with tract shapes from Gunnar Fant's book |
| [Computer History Museum](https://www.computerhistory.org/revolution/computer-graphics-music-and-art/15/221) | Web page | Kelly | Mathews | Not stated | Not stated |

*Read: every source in the table was read directly. The Denes paper was read in full and its sentence on the song was checked on the scan. It says that Kelly and Gerstman "programmed an IBM 7090 to say 'To be or not to be…' and sing 'Daisy, Daisy,…'". The 1963 sleeve does not name the tune; [listeners at WFMU](https://www.wfmu.org/365/2003/062.shtml) identify it as "Daisy".*

**Year.** The Library of Congress, Smith and the museum give 1961. Mathews's best estimate in 2011 was "sometime in 1962". Guinness World Records gives 1960.

**Machine.** All three documents from the 1960s that name a machine (the 1961 abstract, the 1962 record cover, the 1965 paper) say IBM 7090. The IBM 704 appears only in the later accounts. [HistoryofInformation.com](https://historyofinformation.com/detail.php?entryid=4445) changed its entry from 7094 to 7090 in August 2026.

**Interpretation (mine).** Two contemporary facts point to the formant synthesiser. Denes, a Bell Labs colleague, names Gerstman and cites the formant paper. The 1963 sleeve describes the same card input and the same number of control signals as that paper. Two facts point the other way. Mathews, who took part, names Lochbaum, although 49 years later. Smith gives a specific detail, tract shapes from Fant's book, that only makes sense for a tube model. There may also have been more than one version. I cannot settle this with the sources that I read.

**Wording that the sources support.** "In 1961 or 1962 a computer at Bell Labs sang 'Daisy Bell'. John Kelly programmed the voice, with Carol Lochbaum according to Max Mathews, or with Louis Gerstman according to a 1965 Bell Labs paper. Mathews programmed the accompaniment. In 1962 Kelly and Lochbaum also published the tube model from which the present simulation descends."

**Not obtained.** Klatt (1987), "Review of text-to-speech conversion for English"; his [list of recordings](http://www.festvox.org/history/klatt.html) credits the first computer program for phonemic synthesis by rule to Kelly and Gerstman, 1961. Also not obtained: Story's chapter on the history of speech synthesis in the *Routledge Handbook of Phonetics* (2019), and A. M. Noll's timeline.

## 2. Two-mass vocal fold models

Before the two-mass model there was a one-mass model: Flanagan, J. L., Landgraf, L. L. (1968), "Self-oscillating source for vocal-tract synthesizers", *IEEE Transactions on Audio and Electroacoustics* 16(1), 57–64, DOI [10.1109/TAU.1968.1161949](https://doi.org/10.1109/TAU.1968.1161949) (*abstract only*).

### Ishizaka and Flanagan (1972)

Ishizaka, K., Flanagan, J. L. (1972). Synthesis of Voiced Sounds From a Two-Mass Model of the Vocal Cords. *Bell System Technical Journal* 51(6), 1233–1268. [Scan at archive.org](https://archive.org/download/bstj51-6-1233/bstj51-6-1233.pdf).
*Read: the original paper, through the machine-read text of the scan. The pages with the parameters (1249 and 1250) were checked by eye. Parts of sections 10.4 and 10.5 were not read.*

Each vocal fold is two masses on springs, coupled by a third spring. The paper connects this to a four-section vocal tract with hard walls and obtains self-sustained oscillation that depends on lung pressure, on fold tension and on the load of the tract.

**Standard ("typical") parameter values, pages 1249 to 1250**

| Quantity | Symbol | Value | SI |
|---|---|---|---|
| Lower mass | m1 | 0.125 g | 1.25 × 10⁻⁴ kg |
| Upper mass | m2 | 0.025 g | 2.5 × 10⁻⁵ kg |
| Lower thickness | d1 | 0.25 cm | 2.5 mm |
| Upper thickness | d2 | 0.05 cm | 0.5 mm |
| Lower stiffness | k1 | 80 kdyn/cm | 80 N/m |
| Upper stiffness | k2 | 8 kdyn/cm (see note) | 8 N/m |
| Coupling stiffness | kc | 25 kdyn/cm | 25 N/m |
| Glottis length | l_g | 1.4 cm | 14 mm |
| Rest area, both masses | A_g01, A_g02 | 0.05 cm² | 5 mm² |
| Subglottal pressure | P_s | 8 cm H2O | about 785 Pa |
| Non-linear spring coefficients | η_k1, η_k2 | 100 (unit not printed; cm⁻² from the equation) | 10⁶ m⁻² |
| The same during collision | η_h1, η_h2 | 500 | 5 × 10⁶ m⁻² |
| Collision stiffness | h1, h2 | 3 k1, 3 k2 | 240, 24 N/m |
| Damping ratio, open | ζ1, ζ2 | 0.1, 0.6 | |
| Damping ratio, closed | ζ1, ζ2 | 1.1, 1.6 | |

Note on k2: the running text prints "8 dyn/cm". This is a misprint. A footnote on the same page uses k2 = k1/10. A later paper that uses the standard values gives 8,000 dyn/cm (Lucero, J. C. (1996), Bifurcations in a two-mass model of the vocal folds, *Journal of the Acoustical Society of Japan (E)* 17(4), 211–213, DOI [10.1250/ast.17.211](https://doi.org/10.1250/ast.17.211); *read: full text*).

**Equations worth copying**

- Spring force: k x (1 + η x²). During collision a second spring of the same form is added.
- Damping: r = 2 ζ √(m k).
- Air flow: entry loss factor 1.37; viscous resistance 12 µ l_g² d / A³ for each mass; a Bernoulli pressure step between the masses; at the exit a pressure recovery with coefficient 2N(1 − N), where N is glottal area divided by tract area.
- Pitch control: a tension factor Q divides masses and thicknesses and multiplies stiffnesses. The coupling works better when it is multiplied by Q². The fundamental frequency is roughly proportional to Q.

**Behaviour to test an implementation against**

- The upper mass lags the lower mass by about 55 degrees.
- The glottis is open for about 0.6 of each cycle.
- The fundamental frequency rises by 2 to 3 Hz for each cm H2O of lung pressure.
- Oscillation stops when the rest area exceeds about 0.25 cm² at the typical setting.

### Steinecke and Herzel (1995)

Steinecke, I., Herzel, H. (1995). Bifurcations in an asymmetric vocal-fold model. *Journal of the Acoustical Society of America* 97(3), 1874–1884. DOI [10.1121/1.412061](https://doi.org/10.1121/1.412061).
*Read: abstract only. The equations and values below come from two secondary sources, both read in the relevant parts.*

The paper simplifies the two-mass model and shows that a strong tension difference between left and right fold leads to subharmonics and chaos.

The equations, as restated by Guasch, Freixes, Arnela and Van Hirtum (2024, *Chaos, Solitons & Fractals* 182, 114740, DOI [10.1016/j.chaos.2024.114740](https://doi.org/10.1016/j.chaos.2024.114740), [author copy](https://dau.url.edu/bitstream/20.500.14342/5151/1/GuaschFreixesArnelaVanHirtum.pdf)):

- Springs are linear. The influence of the tract and the trachea is dropped.
- The flow follows Bernoulli up to the narrowest point and is a jet after it, so the upper mass feels no driving pressure.
- Areas: a_i = a0_i + 2 L x_i.
- Pressure on the lower mass: P1 = P_s [1 − Θ(a_min) (a_min / a1)²] Θ(a1), with a_min the smaller of a1 and a2. The driving force is P1 L d1.
- Collision force, active when a_i < 0: c_i a_i / (2 L).
- Flow: U = √(2 P_s / ρ) a_min Θ(a_min). Θ is a smooth step function, tanh(50 z / z0) for positive z.

Values, in the units cm, g, ms used by both sources:

| Quantity | Value | SI |
|---|---|---|
| m1, m2 | 0.125, 0.025 g | |
| k1, k2, kc | 0.08, 0.008, 0.025 g/ms² | 80, 8, 25 N/m |
| c1, c2 (collision) | 0.24, 0.024 g/ms² | 240, 24 N/m |
| r1 (damping) | 0.02 g/ms | 0.02 N s/m |
| r2 (damping) | **0.02 or 0.01 g/ms: the two sources disagree** | 0.02 or 0.01 N s/m |
| d1, d2, L | 0.25, 0.05, 1.4 cm | |
| a01, a02 | 0.05 cm² | |
| P_s | 0.008 g/(cm ms²) | 800 Pa |

The first source is Robertson, Zañartu and Cook (2016), Comprehensive, Population-Based Sensitivity Analysis of a Two-Mass Vocal Fold Model, *PLoS ONE* 11(2), e0148309, DOI [10.1371/journal.pone.0148309](https://doi.org/10.1371/journal.pone.0148309), Table 1. It states that these are the nominal values of Steinecke and Herzel and gives r2 = 0.02. The second is Table 1 of Guasch et al. (2024), which gives r2 = 0.01.

Three practical points:

- Sommer, Erath, Zañartu and Peterson (2012, *JASA* 132(4), EL271–EL276, DOI [10.1121/1.4734013](https://doi.org/10.1121/1.4734013); *abstract only*) correct an error in the contact forces of this model. According to the abstract it concerns folds with *asymmetric* tissue properties. My inference is that a symmetric voice is not affected.
- With equal rest areas the driving force is exactly zero at rest. A deterministic model started at rest therefore never starts to vibrate. It needs a small push, noise, or slightly different rest areas. (Source: methods section of a 2026 Zenodo report, record 23457593, "Easy and hard voice onset in a noisy two mass model", which is not peer reviewed. The statement also follows from the pressure equation above.)
- An earlier paper by Guasch et al. (2022, DOI [10.1016/j.chaos.2022.112188](https://doi.org/10.1016/j.chaos.2022.112188)) prints m1 = 2.5 g and m2 = 0.125 g in the author copy that I saw. This contradicts all other sources and should not be copied.

### Survey

Birkholz, P. (2011). A survey of self-oscillating lumped-element models of the vocal folds. *ESSV 2011*, 47–58. [PDF](https://www.essv.de/pdf/2011_47_58.pdf). *Read: full text.*
About 40 models are compared. Points that bear on this project: a moving point of flow separation and a coupled tract and trachea matter; pressure recovery at the glottal exit is disputed, and one cited study finds it below 10 % in most conditions (section 3.5 has a newer measurement of 29 % for expansions in general); most models with few masses cannot produce the range from pressed to breathy voice; few models have been tested by listeners; voice onset and offset in running speech remain open problems. The survey lists no parameter values.

## 3. Birkholz: VocalTractLab, coarticulation, triangular glottis, yielding walls

### 3.1 Coarticulation model (PLoS ONE 2013)

Birkholz, P. (2013). Modeling Consonant-Vowel Coarticulation for Articulatory Speech Synthesis. *PLoS ONE* 8(4), e60603. DOI [10.1371/journal.pone.0060603](https://doi.org/10.1371/journal.pone.0060603) ([PMC3628899](https://pmc.ncbi.nlm.nih.gov/articles/PMC3628899/), CC BY).
*Read: full text, from the Europe PMC copy (its inline formulas are missing).*

- *Idea.* A consonant has a different tract shape in each vowel context. The model stores three reference shapes per consonant, measured next to /a/, /i/ and /u/. For any other vowel it takes a weighted average of the three. The weights say where the vowel lies between /a/, /i/ and /u/. Tongue and lips get separate weights.
- *Data.* MRI of one German speaker, plus 23 tract parameters. Fine-tuning of the vowel shapes reduced the formant error from 9.9 % to 1.2 %.
- *Stops.* The tongue or lips aim at a virtual target beyond the contact, for example 10 mm above the palate for /d/ in /da/. This gives firm closure and a fast release.
- *Movement.* Parameters follow a critically damped sixth-order system. Time constants: 7 ms for /l/, 15 ms for /b d g r/, 25 ms for /m n/.
- *Voicing.* The glottis is a geometric model after Titze and does not oscillate by itself. Lung pressure is 1000 Pa. Measured mean voice onset times are 18 ms for /b/, 22 ms for /d/ and 38 ms for /g/.
- *Result.* In a closed-choice test of 56 consonant–vowel syllables with 20 listeners, vowels were 95.4 % correct and consonants 82.4 % (b 73.1, d 71.9, g 83.1, l 100, r 81.3, m 67.5, n 100). Natural syllables were at about 98 to 99 %.
- *Limitation named by the author.* The noise source.

The stated limitation and the low scores for /b d m/ show which sounds to expect trouble with, even when MRI shapes are available.

### 3.2 The VocalTractLab system

VocalTractLab combines a three-dimensional tract model derived from MRI, a choice of three glottis models (geometric, which is the default; triangular; two-mass) and a one-dimensional simulation of flow and sound in a tube with changing area. Recent versions have 19 tract parameters and 11 glottis parameters (Krug et al. 2026) or 10 (Zhang and Birkholz 2026). The software is at https://www.vocaltractlab.de.

Zhang, T., Birkholz, P. (2026). Joint Estimation of Source and Filter Parameters for Speaker Adaptation in Articulatory Speech Synthesis. *ESSV 2026*, 102–111. *Read: full text.* Before this paper VocalTractLab had one adult male German speaker. It adds a man and a woman. Rest length and rest thickness of the vocal folds are set to 1.6 cm and 0.45 cm for the man, and to 1.2 cm and 0.4 cm for the woman.

Zhang, T., Huang, Z., Birkholz, P. (2026). Improved modeling of vocal fold contacting and de-contacting in a geometric vocal fold model. *Interspeech 2026*, 3518–3522. DOI [10.21437/Interspeech.2026-753](https://doi.org/10.21437/Interspeech.2026-753). [PDF](https://www.vocaltractlab.de/publications/zhang-2026-interspeech.pdf). *Read: full text.* In the geometric model the edges of the folds follow a cosine that is cut off at contact. This version slows the movement near contact. 27 listeners preferred it in 58.1 % of the pairs, and the mean rating of naturalness rose from 2.68 to 3.02 on a scale of 5.

*Values to compare a self-oscillating model with.* In that paper the amplitude is set to 0.63 mm at 800 Pa for folds of 1.6 cm. In the study before it (Birkholz, Drechsel and Stone 2019, *Interspeech 2019*, 3765–3769, DOI [10.21437/Interspeech.2019-2410](https://doi.org/10.21437/Interspeech.2019-2410); *abstract only*), listeners found the voice most natural when the upper edge lagged behind the lower edge by 70 degrees for a man and by 50 degrees for a woman.

### 3.3 Two-mass model with a triangular glottis (Interspeech 2011)

Birkholz, P., Kröger, B. J., Neuschaefer-Rube, C. (2011). Synthesis of breathy, normal, and pressed phonation using a two-mass model with a triangular glottis. *Interspeech 2011*, 2681–2684. DOI [10.21437/Interspeech.2011-685](https://doi.org/10.21437/Interspeech.2011-685). [PDF](https://www.isca-archive.org/interspeech_2011/birkholz11b_interspeech.pdf).
*Read: full text.*

**The problem it solves.** In the classic model both folds are parallel, so the glottis opens and closes along its whole length at once. Voice quality then hardly changes with the rest position. In this version the folds meet at the front and are apart at the back, so the glottis closes gradually like a zip.

**Geometry.** z runs from the back (z = 0) to the front (z = l). For mass i with displacement x_i and rest displacement x_rest,i at the back:

- Half-width: w_i(z) = max{0, x_rest,i (1 − z/l) + x_i}
- Area: A_i = 2 ∫ w_i(z) dz from 0 to l
- If x_rest,i is negative (folds pressed together): A_i = max{0, 2 l (x_rest,i + x_i)}

**Motion.** With α_i the fraction of the length that is in contact and x*_rest,i the rest displacement at the middle of the contact zone:

- F1 = m1 x1″ + r1 x1′ + k1 x1 + k_col1 α1 (x1 + x*_rest1) + kc (x1 − x2)
- F2 = m2 x2″ + r2 x2′ + k2 x2 + k_col2 α2 (x2 + x*_rest2) + kc (x2 − x1)

**Driving forces.** l_open,i is the open part of the length:

- F1 = P1 d1 l_open1 + 0.25 (P_sub + P1) d_in l
- F2 = P2 d2 l_open2 + 0.25 (P2 + P_supra) d_out l

The second term in each line is the pressure on the slanted entry and exit. It pushes on the folds even when the glottis is closed.

**Parameters (Table 1).** q is the tension factor that sets the pitch; q = 1 is the reference.

| Quantity | Value |
|---|---|
| Length l | 1.3 √q cm |
| Thickness d1, d2 | 0.25/√q, 0.05/√q cm |
| Mass m1, m2 | 0.125/q, 0.025/q g |
| Stiffness k1, k2 | 80 q, 8 q N/m |
| Coupling kc | 25 q² N/m |
| Collision stiffness k_col1, k_col2 | 240 q, 24 q N/m |
| Damping ratio ζ1, ζ2 | 0.1 + α1, 0.6 + α2 |
| Entry and exit thickness d_in, d_out | 4.0, 1.0 mm |

The authors say the values are adopted from Ishizaka and Flanagan (1972). Compared with that paper, the springs are linear, the length is 1.3 instead of 1.4 cm, and the thickness scales with 1/√q instead of 1/Q. The √q entries come from the text layer of the PDF; root signs are also visible on the rendered page for length and thickness.

**Flow and noise.** Bernoulli flow up to the narrowest section, separation at its exit, no pressure recovery. The strength of the breath noise is proportional to the square of the Reynolds number. The equations are solved by finite differences at 44,100 Hz.

**Result.** At 1 kPa and 120 Hz, rest displacements from −0.2 to 0.7 mm gave voices that ten listeners rated from pressed to breathy. The classic model sounded normal to slightly pressed at all settings.

### 3.4 Yielding wall parameters

Birkholz, P. (2005). *3D-Artikulatorische Sprachsynthese*. Dissertation, Universität Rostock (in German). [PDF](https://www.vocaltractlab.de/publications/birkholz-2005-dissertation.pdf).
*Read: sections 2.4 to 2.7, 3.3.4, 3.4.4 and 3.5. Tables 2.3, 2.4 and 3.1 and equation 3.46 were checked on the rendered pages.*

All values are per unit of wall area (Table 3.1, p. 63, credited there to Ishizaka et al. and to Stevens):

| Tissue | Mass M (kg/m²) | Resistance B (kg/(m² s)) | Stiffness K (N/m³) |
|---|---|---|---|
| **Cheek, relaxed (used for pharynx, mouth and nose)** | 21 | 8,000 | 845,000 |
| Cheek, tense | 15 | 10,600 | 333,000 |
| Neck | 24 | 23,200 | 4,910,000 |
| Forearm | 18 | 16,200 | 6,150,000 |
| Range given by Stevens | 10 to 20 | 8,000 to 20,000 | 330,000 to 1,000,000 |

In CGS units the first row is 2.1 g/cm², 800 g/(cm² s) and 84,500 dyn/cm³.

**Warning.** Equation 3.46 on p. 70 of the same thesis gives B = 800 kg/(m² s) together with the same M and K. That is the CGS number with an SI unit. I take it to be a unit slip and would use 8,000 in SI. A later paper of the same author supports this: it quotes Stevens's range as 800 to 2000 dyn s/cm³, which is 8,000 to 20,000 kg/(m² s).

For a tube section of length l, perimeter S and area A:

- Wall branch: mass M/(S l), resistance B/(S l), compliance S l/K.
- Air: compliance A l/(ρ c²), inertance ρ l/(2 A) for each half section.

The walls of the trachea and lungs use M = 3.0 kg/m², K = 845,000 N/m³, and B falling from 10,000 at the alveoli to 1,000 kg/(m² s) at the top of the trachea. The resulting resonances of the lower airways are 651, 1313 and 1983 Hz, against 640, 1400 and 2100 Hz measured. The lower airways have 34 sections. The trachea has 12 sections of 1.0 cm with an area of 2.54 cm².

The author reports that, in his experience, a geometric glottis model sounded more natural than the self-oscillating Ishizaka–Flanagan model. This is a warning for the present project. The 2011 triangular model was a later attempt to repair the self-oscillating kind.

**Newer values, estimated from real speakers.** Birkholz, P., Zhang, T. (2025). Evaluation of a model for sound radiation from the vocal tract wall. *Interspeech 2025*, 359–363. DOI [10.21437/Interspeech.2025-482](https://doi.org/10.21437/Interspeech.2025-482). [PDF](https://www.isca-archive.org/interspeech_2025/birkholz25_interspeech.pdf). *Read: full text.*

The hum during the closure of /b d g/ leaves the body through the skin. The authors recorded it for six German men and searched for the wall values with which VocalTractLab reproduces it best (from 0 to 800 Hz):

| Speaker | Stiffness K (N/m³) | Resistance B (kg/(m² s)) | Mass M (kg/m²) | Remaining error (dB) |
|---|---|---|---|---|
| 1 | 1,000,000 | 14,000 | 20 | 2.62 |
| 2 | 650,000 | 8,000 | 20 | 2.99 |
| 3 | 1,000,000 | 20,000 | 20 | 3.46 |
| 4 | 650,000 | 14,000 | 20 | 2.92 |
| 5 | 1,000,000 | 8,000 | 20 | 3.82 |
| 6 | 1,000,000 | 20,000 | 20 | 2.26 |

(I converted the values from CGS units.)

- The search tried only three values for each parameter, so the estimates are coarse. The mass was at the upper end of the tested range for every speaker.
- The authors call it an acceptable simplification to use the same values for the whole tract. They suggest the stiffness as the parameter that controls how long voicing lasts during a closure.
- *How to add the sound.* Sum the volume velocities of all wall branches, and pass the sum through the same radiation filter as the sound from the mouth.

*Why it matters.* This sound is what makes a voiced stop audible while the mouth is closed. A simulation that radiates only from the mouth and the nose lacks it (my inference).

### 3.5 Energy losses of the air flow in the tube

This was not asked for, but it concerns every tube model with constrictions.

**Birkholz, P., Häsner, P. (2024).** Measurement and simulation of pressure losses due to airflow in vocal tract models. *Interspeech 2024*, 3105–3109. DOI [10.21437/Interspeech.2024-1970](https://doi.org/10.21437/Interspeech.2024-1970). [PDF](https://www.isca-archive.org/interspeech_2024/birkholz24_interspeech.pdf).
*Read: full text; equations and values checked on the rendered pages.*

The paper gives one rule for the glottis and the tract. It was fitted to flow measurements on printed models: a cylinder and six vowels, combined with glottal slits 1 to 8 mm wide.

- *Viscous pressure drop over section i:* ΔP = l_i · R_ref · (A_ref / A_i)^2.9 · U, with A_ref = 1 cm² and R_ref = 347,922 Pa s/m⁴.
- *Kinetic pressure change from section i to i + 1:* ΔP = k · (ρ/2) · (1/A²_(i+1) − 1/A²_i) · U². Here k = 1 where the tube narrows and k = 0.29 where it widens. Nothing is recovered at the open end.
- *Area of a section:* the minimum of the continuous area function within the section, and not the mean.
- *Quality of the fit.* The error is 14.9 %. With Poiseuille's law and no pressure recovery it is 20.9 %. Changing only one of the two rules makes it worse (28.0 % and 31.2 %). They have to be used together.

*My remarks.* At an area of 0.1 cm² this viscous resistance is about 60 times that of Poiseuille's law, so it matters for fricatives. The narrowest glottis in the experiment had an area of 0.16 cm². A vibrating glottis is often narrower than that, and there the rule is an extrapolation.

**Birkholz, P., Häsner, P. (2026).** Viscous and Kinetic Losses in Transmission-Line Models of the Vocal Tract. *IEEE Access* 14, 133468–133479. DOI [10.1109/ACCESS.2026.3728208](https://doi.org/10.1109/ACCESS.2026.3728208).
*Read: abstract only. The article is open access, but the publisher refuses scripts.* It extends the work above with measured bandwidths. The best fit now uses a power law defined piecewise over the area, and fixed recovery coefficients for the glottis and for the tract. The authors write that the equations "can be directly applied" in articulatory synthesisers. *Recommendation:* open this paper in a browser before the loss model of the simulator is fixed.

**Two measurements to test a simulator against** (*both abstract only*).

- Birkholz, Blandin and Kürbis (2023), Bandwidths of vocal tract resonances in physical models compared to transmission-line simulations, *JASA* 153(6), 3281–3291, DOI [10.1121/10.0019682](https://doi.org/10.1121/10.0019682): simulated resonances are narrower than those of printed models. The usual simple loss terms underestimate the losses.
- Birkholz, Häsner and Kürbis (2022), Acoustic comparison of physical vocal tract models with hard and soft walls, *ICASSP 2022*, 8242–8246, DOI [10.1109/ICASSP43922.2022.9746611](https://doi.org/10.1109/ICASSP43922.2022.9746611): with soft walls the first three resonances below 2 kHz are higher and broader. Their bandwidths fall within the 50 to 90 Hz measured in humans. With hard walls they are too narrow.

## 4. Dresden Vocal Tract Dataset (DVTD)

Birkholz, P., Kürbis, S., Stone, S., Häsner, P., Blandin, R., Fleischer, M. (2020). Printable 3D vocal tract shapes from MRI data and their acoustic and aerodynamic properties. *Scientific Data* 7, 255. DOI [10.1038/s41597-020-00597-w](https://doi.org/10.1038/s41597-020-00597-w). [Article](https://www.nature.com/articles/s41597-020-00597-w).
*Read: full text. The dataset was downloaded and opened.*

### Where, licence, size

- Download: figshare collection https://doi.org/10.6084/m9.figshare.c.4869732, complete archive https://doi.org/10.6084/m9.figshare.11897187.v1 (one zip file, 1.13 GB). Also linked from https://www.vocaltractlab.de/index.php?page=dvtd.
- Licence as shown by figshare for the complete archive: **CC0** (no conditions). Citing the paper is still good practice.
- Saved here: `/home/user/work/data/dvtd/dvtd.zip`. The checksum matches the one that figshare publishes. Unpacked, without the raw MRI slices, in `/home/user/work/data/dvtd/extracted/` (1.7 GB).

### What it contains

22 sustained German sounds (16 vowels, /l/ and the fricatives /f s ʃ ç x/) from one man (39 years, 1.85 m) and one woman (32 years, 1.64 m). There are no stops, no nasals and no nasal cavity.

**There are no area functions.** They would have to be computed from the surface meshes. There *are* transfer functions, both measured on 3D-printed models and calculated by finite elements.

Files for each sound, where XX stands for a label such as `s1-01-bahn-tense-a`:

| File | Content |
|---|---|
| `XX-inner-surface.stl`, `XX-inner-surface-closed.stl` | Air space surface, binary triangle mesh in mm, open or closed at glottis and lips |
| `XX-printable-*.stl` | Solid models with 4 mm walls, whole and in halves |
| `XX-fem.msh` | Volume mesh for finite elements, Gmsh 2.2 text format |
| `XX-vvtf-calculated.txt` | Calculated transfer function: one header line, then frequency (Hz), linear magnitude, phase (rad); steps of 0.961304 Hz up to 10 kHz |
| `XX-vvtf-measured.txt` | The same quantities measured on the printed model; valid from 100 Hz to 10 kHz only, set to magnitude 1 and phase 0 elsewhere |
| `XX-noise-metadata.txt` | Six rows (0.5 to 3 W of flow power): power (W), flow (m³/s), subglottal pressure (Pa), sound level (dB) |
| `XX-noise-psd.txt` | Noise spectra for the same six levels in Pa²/Hz, steps of 46.9 Hz; three comment lines and a header |
| `XX-noise-500mW.wav` … `3000mW.wav` | 10 s recordings of the flow noise, 48 kHz. The files are 24-bit integer, although the paper says floating point. Full scale is 12.62 Pa at the microphone |
| `XX-sweep-*.wav` | Raw sweep recordings, 96 kHz, 24 bit |
| `XX-reference-sound.wav` | The speaker saying the sound, 44.1 kHz |
| `XX-model-sound.wav` | The printed model excited by a reed or by air flow, 48 kHz |
| `XX-mri/*.ima` | Raw MRI slices, 1.2 × 1.2 × 1.8 mm (still in the zip file only) |

I also wrote `/home/user/work/data/dvtd/dvtd_summary.csv`. It has one row per sound with the first five peaks of each transfer function and the flow, pressure and sound level at all six power levels. The first three calculated peaks agree with Tables 3 and 4 of the paper to within rounding for almost all sounds. The measured peaks were picked automatically, and a few of them are spurious (for example the third one of `s1-15-bass-lax-a`).

### Reference numbers for testing a simulator

First three resonances, calculated, in Hz:

| Sound | Man (s1) | Woman (s2) |
|---|---|---|
| /aː/ | 514, 1105, 2304 | 758, 1393, 3149 |
| /iː/ | 192, 1794, 2612 | 225, 2501, 3515 |
| /uː/ | 197, 661, 1917 | 334, 857, 2728 |
| /ɛː/ | 435, 1587, 2214 | 678, 1899, 2825 |
| /ə/ | 329, 1561, 2223 | 512, 1500, 2574 |

Turbulence noise of the man's printed models at 0.5 W (typical for normal speech according to the paper), microphone 30 cm in front and 30 cm to the side:

| Sound | Flow (cm³/s) | Pressure (Pa) | Level (dB) |
|---|---|---|---|
| /ʃ/ | 466 | 1075 | 62.5 |
| /s/ | 512 | 982 | 55.9 |
| /ç/ | 535 | 930 | 57.5 |
| /x/ | 1193 | 420 | 54.3 |
| /f/ | 908 | 551 | 44.7 |

### Three cautions

- The models have hard walls and a closed or hard glottal end. The first resonances of close vowels (150 to 200 Hz for the man) are therefore lower than in real speech. My inference: compare a simulation with these numbers with its wall vibration switched off.
- The noise values were measured with a fixed glottal hole of 10 mm diameter. Real speech has a smaller opening.
- Listeners recognised the printed models less often than the real speaker: man, long vowels 68.3 % against 78.6 %, fricatives 64.4 % against 82.6 %; woman, 57.0 % against 77.4 % and 35.6 % against 65.8 %. Even natural isolated sounds are far from 100 % when context is missing. This is a useful ceiling when single sounds are judged.

## 5. Models that learn to speak with a simulated vocal tract

### The question this section answers

Has anyone already gone from babbling to unpractised sentences with a physical vocal tract, and how intelligible was it?

**Short answer.** The separate pieces exist, some of them very recent. I did not find a peer-reviewed system that combines all of them. Three results come close enough that the report must cite them.

1. *TensorTract* (2023) goes from phonemes to speech for whole, unpractised German sentences through a physical simulator (VocalTractLab), with a controller learned from random simulated speech. Word error rate 0.28 for male and 0.25 for female speakers, about the same as hand-written rules.
2. *TensorTract3* (2026) reaches 7.3 % word error rate for unseen English sentences through the same simulator. It starts from a recording of the sentence, so it copies speech. It does not read a text.
3. *Xu et al.* (2024), *van Niekerk et al.* (2023) and *Krug et al.* (2023, journal paper) use a speech recogniser as the listener, as the present project does. They stop at isolated phonemes and words.

The following is my inference from these papers, not a statement made in any of them. The combination "random babbling, then practice judged by a recogniser, then English text to unpractised sentences, with vocal folds that oscillate by themselves" appears to be open. The evidence for that is "not found in 9 open-ended searches with different wordings (extended mode), in 7 look-ups of related papers and in the citation lists of 6 key papers". That is weaker than "new". One unreviewed GitHub project, which I did not open, may contradict it (see 5.6).

### 5.0 Overview table

"Physical" means that the sound is computed by an acoustic simulation of the tract. "Neural" means that a trained network turns articulator positions into sound. All error rates are for sentences unless stated otherwise. They come from different recognisers and different sentences, so they cannot be ranked against each other.

| System | Input | Sound made by | How control was learned | Unpractised sentences? | Intelligibility reported |
|---|---|---|---|---|---|
| Krug, Stone, Birkholz 2021 | German text | Physical (VTL) | Not learned, rules | Yes | Median WER 0.04 to 0.14 for the group of five weakest systems, which includes VTL |
| TensorTract 2023 | German phonemes with natural timing | Physical (VTL) | Random simulated speech, then a network | Yes | WER 0.28 (male), 0.25 (female); rules 0.25 (0.25); natural 0.04 (0.03) |
| TensorTract3 2026 | Recording | Physical (VTL) | Random simulated speech plus acoustic loss | Yes | WER 7.32 % (English), natural speech 4.85 % |
| Chen, Lee, Sitzmann 2026 | Recording | Physical (own differentiable tube model) | Self-supervised on LibriTTS-R | Yes | WER 5.30 %, natural speech 3.91 % |
| Sun, Huang, Wu 2022 | Recording | Physical (VTL) | Sample and train on own output | Yes | STOI 0.82; WER 62.6 % when re-tested by Grafé et al. 2026 |
| Grafé et al. 2026 | Recording | Physical (VTL) | Copy synthesis | Yes | WER 43.9 %, recordings 12.5 % |
| Xu et al. 2024 | Target word | Physical (VTL) | Recogniser as listener | No, 17 words | 76 % of phonemes correct by listeners, natural 95 % |
| van Niekerk et al. 2022 | Target syllable | Physical (VTL) | Recogniser as listener | No, 150 syllables, each searched separately | 85.1 % of syllables, judged by the *same* recogniser that guided the search |
| van Niekerk et al. 2023 | Target word | Physical (VTL) | Recogniser features as listener | No, 13 words | 55.4 % words correct (recogniser), natural 80.6 % |
| Krug et al. 2023 (TASLP) | Target phoneme | Physical (VTL) | Recogniser as listener | No, 26 phonemes | 96.9 % correct for hand-picked best, 75.0 % for lowest loss |
| Xu et al. 2023 | Target word | Physical (VTL) | Recogniser as listener | No, 5 words | 64.9 % in a choice of five words (20 listeners) |
| Story 2013 | Parameters set by hand | Physical (TubeTalker) | Not learned | No, 2 words and 2 phrases | 85 to 100 % of words correct (39 listeners) |
| Cámara et al. 2026 | English word | Physical (Pink Trombone) | Not learned, targets set by hand | Single words only | STOI about 0.75; no recogniser or listener test |
| Elija 2014 | Caregiver's reply | Physical (Maeda) | Unsupervised babbling, then caregiver | No, 40 to 72 words per caregiver | None independent |

### 5.1 Whole sentences through a physical simulator

**Krug, P. K., Birkholz, P., Gerazov, B., van Niekerk, D. R., Xu, A., Xu, Y. (2023).** Self-Supervised Solution to the Control Problem of Articulatory Synthesis. *Interspeech 2023*, 4329–4333. DOI [10.21437/Interspeech.2023-2173](https://doi.org/10.21437/Interspeech.2023-2173). [PDF at UCL](https://discovery.ucl.ac.uk/10178237/1/krug23_interspeech.pdf), [demo](https://tensortract.github.io).
*Read: full text; Table 1 checked on the rendered page.*

This is the closest published precedent for "phonemes in, unpractised sentences out".

- *Method.* The authors draw 10,000 random open vocal tract states and reduce them to 120 vowel-like states. They add 4,320 consonant states, found by optimising the area function for prescribed places of constriction, without synthesis. Random chaining of these states gives about 150 hours of simulated speech. A vector-quantised autoencoder is trained on this and on about 2,000 hours of natural German. A phoneme-to-latent network is then trained on annotated German speech.
- *Test.* 100 short German sentences by 12 speakers, with the natural phoneme durations supplied, scored by Google speech-to-text.
- *Result, WER for male (female) speakers.* Natural speech 0.04 (0.03). Phonemes through learned control and VTL 0.28 (0.25). Rule-based VTL 0.25 (0.25). Recording through learned control and VTL 0.56 (0.52). The authors call the learned control "basically on a par with the rule-based VTL synthesis".
- *Differences from the present project.* The language is German. The glottis is a geometric model, not self-oscillating. Durations come from natural speech. Consonant places are given by hand. A large labelled corpus is used. There is no practice loop with a recogniser.

**Krug, P. K., Wagner, C., Birkholz, P., Stich, T. (2025).** Precisely Controllable Neural Speech Synthesis. *ICASSP 2025*, 1–5. DOI [10.1109/ICASSP49660.2025.10890772](https://doi.org/10.1109/ICASSP49660.2025.10890772) (TensorTract2).
*Read: abstract only.* Error rates come from other papers: 23.09 % on LibriTTS-R test-clean (TensorTract3 paper, Whisper large-v3), 13.00 ± 1.82 % on LibriTTS-R (Chen et al. 2026), 49.9 % on the Haskins HPRC sentences (Grafé et al. 2026, Whisper small). The spread shows how strongly such figures depend on test set and recogniser.

**Krug, P. K., Wagner, C., Birkholz, P., Stich, T. (2026).** TensorTract3: Pushing the Limits of Articulatory Speech Synthesis. In G. Wirsching (ed.), *Studientexte zur Sprachkommunikation: Elektronische Sprachsignalverarbeitung 2026*, TUDpress, Dresden, 112–119. [PDF](https://www.essv.de/pdf/2026_112_119.pdf), [demo](https://tensortract3.github.io/).
*Read: full text; Table 1 checked on the rendered page.*

- *Task.* Speech inversion. The input is a recording, and the fundamental frequency is copied from it. The output passes through VocalTractLab (19 tract and 11 glottis parameters, geometric glottis).
- *Learning.* About 430 hours of random simulated utterances, with an acoustic loss passed through a frozen learned model of the synthesiser. A second version is trained on natural speech only (about 550 hours of English and about 2,000 hours of German).
- *Result.* On LibriTTS-R test-clean (about 5,000 sentences, Whisper large-v3) the word error rate is 7.32 % for the version trained on natural speech, 10.22 % for the version trained on simulated speech only, 23.09 % for TensorTract2 and 4.85 % for the natural recordings. On the German KIEL sentences the best version has 9.03 %, against 26.77 % for the rule-based system.
- *A lesson that transfers.* With a loss on articulator positions only, the character error rate was about 83 %. With a strong acoustic loss it fell to 4.9 %. Accurate articulator positions alone were a poor proxy for being understood.
- *A warning that transfers.* Training on natural speech was stopped after one pass because longer training can make the simulator output worse. The authors think that the network then exploits errors of the frozen learned model of the synthesiser.

**Krug, P. K., Stone, S., Birkholz, P. (2021).** Intelligibility and naturalness of articulatory synthesis with VocalTractLab compared to established speech synthesis technologies. *11th ISCA Speech Synthesis Workshop*, 102–107. DOI [10.21437/SSW.2021-18](https://doi.org/10.21437/SSW.2021-18). [PDF](https://www.isca-archive.org/ssw_2021/krug21_ssw.pdf).
*Read: full text; bar heights in the figures not digitised.* This is a complete German text-to-speech system on VocalTractLab with hand-written rules. Fifteen sentences were scored by four commercial recognisers. The five weakest systems, which include VocalTractLab, had median word error rates of 0.04 to 0.14; natural speech and commercial systems had a median of 0.0. Naturalness was 1.51 ± 0.78 on a 1 to 5 scale, natural speech 4.84 ± 0.50 (50 listeners). Copying natural durations and pitch gave *worse* recognition than the rule-based timing. The authors think that longer and more uniform durations help. This is directly relevant to choosing a slow, even speaking rate.

**Chen, E. M., Lee, J. W., Sitzmann, V. (2026).** Reconstructing the Vocal Tract with Differentiable Acoustic Simulation. *NeurIPS 2026*, [arXiv:2609.36737](https://arxiv.org/abs/2609.36737).
*Read: full text; Table 3 checked on the rendered page.* A differentiable tube model (32 sections, frequency domain, parametric glottal source, no nasal tract) is trained to reproduce recordings. Whisper word error rate is 5.30 ± 0.94 %, against 3.91 ± 0.84 % for the recordings and 13.00 ± 1.82 % for TensorTract2. The authors say that the model is meant for reconstruction and not for generating speech.

**Sun, Y., Huang, Q., Wu, X. (2022).** (a) Unsupervised Inference of Physiologically Meaningful Articulatory Trajectories with VocalTractLab, *Interspeech 2022*, 4661–4665, DOI [10.21437/Interspeech.2022-659](https://doi.org/10.21437/Interspeech.2022-659). (b) Unsupervised Acoustic-to-Articulatory Inversion with Variable Vocal Tract Anatomy, *Interspeech 2022*, 4656–4660, DOI [10.21437/Interspeech.2022-477](https://doi.org/10.21437/Interspeech.2022-477).
*Read: full text of both, except the last lines.* The method alternates between sampling around the network's own guess, synthesising the samples with VocalTractLab and training on the resulting pairs. It is close in spirit to learning from one's own babble, applied to copying recorded sentences. STOI was 0.82. Low-pass filtering the articulator movements at 5 Hz made some consonants unclear (STOI 0.74); 10 Hz did little harm (0.81).

**Grafé, H., Arora, V., Van hamme, H. (2026).** Evaluating the Intelligibility-Articulatory Fidelity Trade-Off in Speaker-Dependent Articulatory Copy Synthesis. [arXiv:2612.07208](https://arxiv.org/abs/2612.07208).
*Read: full text.* Copy synthesis with VocalTractLab on the HPRC sentences, Whisper-small word error rate: recordings 12.5 %, two versions of Sun et al. 74.7 % and 62.6 %, TensorTract2 49.9 %, their system 43.9 %.

**Gao, Y., Birkholz, P., Li, Y. (2024).** Articulatory Copy Synthesis Based on the Speech Synthesizer VocalTractLab and Convolutional Recurrent Neural Networks. *IEEE/ACM TASLP* 32, 1845–1858. DOI [10.1109/TASLP.2024.3372874](https://doi.org/10.1109/TASLP.2024.3372874). *Read: abstract only.* Copy synthesis with VocalTractLab. Google recognition rates for unseen speakers: German 73.88 %, English 52.92 %, Mandarin 52.41 %.

**Shibata, H., Zhang, M., Shinozaki, T. (2021).** Unsupervised Acoustic-to-Articulatory Inversion Neural Network Learning Based on Deterministic Policy Gradient. *IEEE SLT 2021*, 530–537. DOI [10.1109/SLT48900.2021.9383554](https://doi.org/10.1109/SLT48900.2021.9383554). *Read: abstract only.* A network learns by deterministic policy gradient to copy unseen utterances through an articulatory synthesiser.

**Weitz, B., Steiner, I., Birkholz, P. (2017).** Gesture-based articulatory text to speech synthesis. *ESSV 2017*.
*Read: full text.* An open-source text-to-speech front end was connected to VocalTractLab for German. The hand-written timing rules gave speech that was "far from intelligible". One experiment used the likelihood of a phoneme classifier as the cost for adjusting gesture durations in recorded sentences; the authors report the best results with a purely spectral distance. There is no word error rate or listener test.

**Story, B. H. (2013).** Phrase-level speech simulation with an airway modulation model of speech production. *Computer Speech & Language* 27(4), 989–1010. DOI [10.1016/j.csl.2012.10.005](https://doi.org/10.1016/j.csl.2012.10.005) ([PMC3596841](https://pmc.ncbi.nlm.nih.gov/articles/PMC3596841/)).
*Read: in part.* This is the closest relative of the present simulator: a time-domain tube model with noise at constrictions, from the author of the area functions in section 8. The folds follow a prescribed motion and do not oscillate by themselves. All control parameters were set by hand. 39 listeners wrote down two words and two phrases. The words correct were 100 % ("Ohio"), 97 % ("Abracadabra"), 85 % ("He had a rabbit") and 97 % ("The brown cow"). Naturalness was still low, with medians of 3 to 4 on a scale of 10. *A noise rule to reuse:* where the Reynolds number Re exceeds 1200, a noise source is switched on immediately downstream. The added flow is N · 4 × 10⁻⁶ · (Re² − 1200²), where N is random noise between −0.5 and 0.5, band-passed from 300 to 3000 Hz. The threshold and the factor were chosen by spectral analysis and informal listening, and they belong to this simulator.

**Cámara, M., Blanco, J. L., Godino-Llorente, J. I., Choi, J.-Y., Shattuck-Hufnagel, S. (2026).** An Acoustic Landmark Database of the English Lexicon via Articulatory Synthesis. [arXiv:2606.23220](https://arxiv.org/abs/2606.23220).
*Read: full text.* The Pink Trombone tube model speaks 115,487 dictionary words, each with a male and a female setting. Targets were set by hand. The mean STOI was 0.75, measured on words from the Harvard sentences against one male speaker who imitated the flat delivery of the synthesiser. The authors call this good but not excellent. No recogniser and no listener was used, and nothing is learned.

**Berthommier, F.** `covtl-pipeline`, [GitHub](https://github.com/FBerthommier/covtl-pipeline).
*Read: README only, second-hand through a page-fetching tool.* It turns English text into sound with VocalTractLab 2.4. It reports no listening test and no error rate, and it does not say whether the control is learned. The related paper (*Assessing a Mathematical Model of Syllable Production via CTW Alignment with EMA Data*, [arXiv:2609.31508](https://arxiv.org/abs/2609.31508), 2026; *read: full text*) treats four vowels and two consonants in French phrases and contains no intelligibility test. So "English text in, sound from a simulated vocal tract out" is not new in itself.

### 5.2 A recogniser as the listener

**Xu, A., van Niekerk, D. R., Gerazov, B., Krug, P. K., Birkholz, P., Prom-on, S., Halliday, L. F., Xu, Y. (2024).** Artificial vocal learning guided by speech recognition: What it may tell us about how children learn to speak. *Journal of Phonetics* 105, 101338. DOI [10.1016/j.wocn.2024.101338](https://doi.org/10.1016/j.wocn.2024.101338). [Record at UCL](https://discovery.ucl.ac.uk/id/eprint/10192527/).
*Read: full text.*

- 17 English words: 13 one-syllable words learned one by one with simulated annealing (10 runs of 2,000 trials, then 10 of 200) and 4 two-syllable words assembled from the learned targets. Timing and pitch came from natural recordings.
- Listeners who wrote down what they heard, with no list of choices, got 76 % of the phonemes right, against 95 % for natural speech. Median scores were 87 % for onsets, 60 % for vowels and 82 % for final consonants.
- Re-used targets worked in the two-syllable words: 88 %, against 95 % for natural speech.
- When the recogniser was replaced by a comparison of spectral features, the score was only 48 %, in an easier multiple-choice test. This supports using a recogniser as the listener.
- Models of one-year-old and three-year-old tracts gave lower scores than the adult tract.
- The authors write that continuous speech "may need new modelling strategies".

**van Niekerk, D. R., Xu, A., Gerazov, B., Krug, P. K., Birkholz, P., Halliday, L., Prom-on, S., Xu, Y. (2023).** Simulating vocal learning of spoken language: Beyond imitation. *Speech Communication* 147, 51–62. DOI [10.1016/j.specom.2023.01.003](https://doi.org/10.1016/j.specom.2023.01.003). [PDF at UCL](https://discovery.ucl.ac.uk/10163859/1/1-s2.0-S0167639323000146-main.pdf).
*Read: full text.* The title in the task is correct. Consonant–vowel gestures for /b d g/ were found by random trial (5,000 valid utterances per run) for 13 words; the final /d/ was a ready-made VocalTractLab shape. The best variant reached 55.4 ± 6.1 % word accuracy with a recogniser that knew the 13 words, against 80.6 ± 4.9 % for natural speech. No sentences.

**van Niekerk, D. R., Xu, A., Gerazov, B., Krug, P. K., Birkholz, P., Xu, Y. (2022).** Exploration strategies for articulatory synthesis of complex syllable onsets. *Interspeech 2022*, 635–639. DOI [10.21437/Interspeech.2022-10689](https://doi.org/10.21437/Interspeech.2022-10689), [arXiv:2204.09381](https://arxiv.org/abs/2204.09381).
*Read: full text; Table 2 checked in layout form.* 150 American English syllables with a consonant cluster, five independent runs for each, 5,000 utterances per run. A recogniser trained on fragments of LibriSpeech is the listener; it gets 73 % on natural test speech. The best order was to learn the vowel first and then both consonants together, with a reward for keeping the consonants close to the vowel shape. This gave 85.1 % of the syllables, 94.0 % of the vowels and 90.9 % of the onsets. The same recogniser guided the search and gave these scores, and the authors warn that they cannot be compared with scores on natural speech. There was no listening test. *Lesson:* learning the middle consonant first was clearly worse (70.5 %). An earlier paper of the group (van Niekerk et al. 2020, *Interspeech 2020*, 4457–4461, DOI [10.21437/Interspeech.2020-2545](https://doi.org/10.21437/Interspeech.2020-2545); *abstract only*) searches for single consonant–vowel sounds and tries speech recognition as a measure of intelligibility.

**Xu, A., Gerazov, B., van Niekerk, D. R., Krug, P. K., Prom-on, S., Birkholz, P., Xu, Y. (2023).** Computational models for articulatory learning of English diphthongs: One dynamic target vs. two static targets. *ICPhS 2023*, Prague, 4140–4144. [PDF](https://www.vocaltractlab.de/publications/xu-2023-icphs.pdf).
*Read: full text.* Five words with diphthongs ("buy", "bay", "boy" and the two words spelled "bow") were learned with VocalTractLab, guided by a phoneme recogniser (10 runs of 4,000 trials for each word). Twenty American listeners chose among the five words. They were right in 64.9 % of the cases when the diphthong was *one moving target*, and in 34.4 % when it was *two fixed targets*. Guessing would give 20 % (my calculation). Taken one by one, the gain was significant for /eɪ/ and /ɔɪ/ (both above 90 % with one moving target) and not for /aʊ/ and /əʊ/, and /aɪ/ was better with two targets. A journal version exists (*Speech Communication* 170, 103225, 2025, DOI [10.1016/j.specom.2025.103225](https://doi.org/10.1016/j.specom.2025.103225); *not read*). For German, Stone and Birkholz (2024, *Speech Communication* 157, 103041, DOI [10.1016/j.specom.2024.103041](https://doi.org/10.1016/j.specom.2024.103041); *abstract only*) come to a different result: two ordinary vowel shapes were enough for natural diphthongs. The question is open, so it is worth trying both.

**Krug, P. K., Birkholz, P., Gerazov, B., van Niekerk, D. R., Xu, A., Xu, Y. (2023).** Artificial Vocal Learning guided by Phoneme Recognition and Visual Information. *IEEE/ACM TASLP* 31, 1734–1744. DOI [10.1109/TASLP.2023.3264454](https://doi.org/10.1109/TASLP.2023.3264454). [Record at UCL](https://discovery.ucl.ac.uk/id/eprint/10168267/).
*Read: full text.* 8 German vowels and 18 consonants before /a/ were learned with a single-phoneme recogniser as the objective (1,000 trials per run, 100 runs per phoneme). In a closed-choice test with 20 listeners the hand-picked best results were 96.9 ± 5.0 % correct. The results with the lowest loss were only 75.0 ± 6.8 % correct (83.9 ± 8.7 % when visual lip information was added). The gap means that the recogniser's own score did not reliably pick the most intelligible solution. Words and sentences are named as future work.

**Murakami, M., Kröger, B., Birkholz, P., Triesch, J. (2015).** Seeing [u] aids vocal learning: Babbling and imitation of vowels using a 3D vocal tract model, reinforcement learning, and reservoir computing. *ICDL-EpiRob 2015*, 208–213.
*Read: full text except the last page.* An early case of a recogniser as the listener: the reward is the confidence of a vowel classifier. [a] and [i] were learned from a neutral shape. [u] was not learned in 10 days of simulation with all 16 parameters free. It was learned when jaw and lip positions were given, as if seen.

**Zurbuchen, P. (2016).** A model of infant speech perception and learning. Thesis, [arXiv:1610.06214](https://arxiv.org/abs/1610.06214). *Read: in part.* An extension of the previous model, for vowels only. It reports a problem that matters here: a listener trained only on adult voices did not recognise the infant model's own vowels. It worked when it was also trained on the infant voice.

**Xu, Y., Xu, A., van Niekerk, D. R., Gerazov, B., Birkholz, P., Krug, P. K., Prom-on, S., Halliday, L. F. (2022).** Evoc-Learn — High quality simulation of early vocal learning. *Interspeech 2022*, 3665–3666. *Read: full text (2 pages).* Describes the open Python system behind the work above.

**Gerazov, B., Krug, P. K., van Niekerk, D., Xu, A., Birkholz, P., Xu, Y. (2024).** In Pursuit for the Best Error Metric for Optimisation of Articulatory Vowel Synthesis. *SPECOM 2024*, LNAI 15300, 227–237. DOI [10.1007/978-3-031-78014-1_17](https://doi.org/10.1007/978-3-031-78014-1_17). [PDF](https://www.vocaltractlab.de/publications/gerazov-2024-specom.pdf).
*Read: full text.* This is the counterpart without a recogniser. 40 combinations of spectral features and distance measures were compared for finding vowels with the adult and the child model of VocalTractLab.

- No feature was clearly best. Mean squared error was slightly better than the other distances.
- Emphasising high frequencies made the vowels worse. Normalising the features helped some vowels and harmed others.
- The distance in *normalised* F1–F2 space agreed well with the judgement of listeners, across the difference in size between speaker and learner.
- *A number for planning the babbling phase:* of 500,000 random tract shapes for each model, only 3 % (adult) and 1.7 % (child) passed the filters for a sustained vowel.

### 5.3 Babbling, caregivers and forward models

**DIVA.** Guenther, F. H., Vladusich, T. (2012). A neural theory of speech acquisition and production. *Journal of Neurolinguistics* 25, 408–422. DOI [10.1016/j.jneuroling.2009.08.006](https://doi.org/10.1016/j.jneuroling.2009.08.006). [Author copy](https://sites.bu.edu/guentherlab/files/2016/12/Guenther_Vladusich_2012_J-of-Neruolinguistics.pdf). *Read: in part (sections 1 to 5.1).* Tourville, J. A., Guenther, F. H. (2011). The DIVA model: A neural theory of speech acquisition and production. *Language and Cognitive Processes* 26(7), 952–981. DOI [10.1080/01690960903498424](https://doi.org/10.1080/01690960903498424). *Read: abstract only.* The model drives a Maeda synthesiser. Random and repeated babbling tunes a mapping from errors in formant space to articulator movements. In a second phase the model imitates new sounds: feedback corrections from each attempt are stored in a feedforward command until the sound comes out right without feedback. The usual unit is the syllable. The parts I read contain no intelligibility test. Meier and Guenther (2023, *Journal of Child Language* 50, 1318–1335, DOI [10.1017/S0305000923000260](https://doi.org/10.1017/S0305000923000260); read in part) describe GODIVA, an extension to sequences such as phrases. An open Python version of DIVA exists (Kinahan, S., Liss, J., Berisha, V., *TorchDIVA*, [arXiv:2210.09334](https://arxiv.org/abs/2210.09334); read in part). It uses a modified Maeda synthesiser. Its built-in targets are four vowels and the word "happy", and its authors call the speech "noticeably artificial".

**Elija.** Howard, I. S., Messum, P. (2014). Learning to Pronounce First Words in Three Languages: An Investigation of Caregiver and Infant Behavior Using a Computational Model of an Infant. *PLoS ONE* 9(10), e110334. DOI [10.1371/journal.pone.0110334](https://doi.org/10.1371/journal.pone.0110334) ([PMC4204867](https://pmc.ncbi.nlm.nih.gov/articles/PMC4204867/)). *Read: introduction and results in full, methods in part, appendices not read.* The simulated infant (Maeda-type tract with a formula-based voice source) discovered 927 motor patterns without supervision. Eight human caregivers responded to them. Six of them then tried to teach words from lists of 219 English, 219 French or 237 German words. Each succeeded with 40 to 72 words (mean 55). The caregiver decided what counted as success. There was no independent listening test.

**Philippsen, A. (2021).** Goal-Directed Exploration for Learning Vowels and Syllables: A Computational Model of Speech Acquisition. *KI – Künstliche Intelligenz* 35, 53–70. DOI [10.1007/s13218-021-00704-y](https://doi.org/10.1007/s13218-021-00704-y). *Read: full text.* VocalTractLab with the triangular glottis model. The learner chooses goals in a two-dimensional sound space and needs at most 500 iterations of 10 trials. It learns five vowels, and /baa/ and /maa/ starting from /aa/. The example speech came from the same simulated tract. Success is measured in the goal space, not by listeners. The author notes, citing earlier work, that learning more syllables in parallel makes performance worse.

**Prom-on, S., Birkholz, P., Xu, Y.** (2013) Training an articulatory synthesizer with continuous acoustic data. *Interspeech 2013*, 349–353. DOI [10.21437/Interspeech.2013-98](https://doi.org/10.21437/Interspeech.2013-98). *Read: full text.* (2014) Identifying underlying articulatory targets of Thai vowels from acoustic data based on an analysis-by-synthesis approach. *EURASIP Journal on Audio, Speech, and Music Processing* 2014:23. DOI [10.1186/1687-4722-2014-23](https://doi.org/10.1186/1687-4722-2014-23). *Read: abstract and results.* VocalTractLab is fitted to recordings by trial and error on spectral features, with segment boundaries set by hand. The 2013 paper treats a vowel sequence, the word "aware" and /jaja'jaja/. The 2014 paper learns nine Thai vowels from 81 two-syllable recordings; 20 listeners identified the synthetic vowels as well as the natural ones. Neither handles overlapping consonants.

**Rasilo, H., Jadoul, Y. (2020).** Discovering Articulatory Speech Targets from Synthesized Random Babble. *Interspeech 2020*, 3715–3719. DOI [10.21437/Interspeech.2020-3186](https://doi.org/10.21437/Interspeech.2020-3186). *Read: full text.* 200 consonant and vowel targets are distilled from 10,000 random babbles and give more varied sounds than random targets. There is no recogniser and no listening test; the authors name recognition by a speech recogniser as future work.

**Rasilo, H., Jadoul, Y., de Boer, B. (2026).** Articulatory acquisition benefits from learning a forward model and using contrastive objectives. *Computer Speech & Language* 104, 102079 (online December 2026; the issue is dated July 2027). DOI [10.1016/j.csl.2026.102079](https://doi.org/10.1016/j.csl.2026.102079). *Read: abstract only.* Methods that learn a forward model "consistently outperform reward-based methods as task complexity increases". A contrastive objective improved pronunciation measures even when the reconstruction error grew. If this holds, a learned forward model is a better plan than plain reward for scaling up to sentences.

**Huckvale, M., Howard, I. (2005).** Teaching a vocal tract simulation to imitate stop consonants. *Interspeech 2005*, 3213–3216. DOI [10.21437/Interspeech.2005-848](https://doi.org/10.21437/Interspeech.2005-848). *Read: full text.* An inverse network trained on only 100 s of random babble imitates one phrase with [b d g]. Good stops required additional labels for place of articulation. A companion paper (Howard and Huckvale 2005, *ZAS Papers in Linguistics* 40, 63–78; *abstract only*) reports that inversion "works well for sounds generated by its own voice", with more work needed for real speech. Xu et al. (2024) judge its sentences as good in vowel quality and poor in consonant quality.

**Warlaumont, A. S., Finnegan, M. K. (2016).** Learning to Produce Syllabic Speech Sounds via Reward-Modulated Neural Plasticity. *PLoS ONE* 11(1), e0145096. DOI [10.1371/journal.pone.0145096](https://doi.org/10.1371/journal.pone.0145096). *Read: abstract and parts.* A spiking network rewarded for salient sounds learns to babble in syllables. It drives the articulatory synthesiser in Praat, which models the tract walls as coupled mass-spring systems, so this is one of the few learning studies on a simulator of the same kind as the present one. It has one motor degree of freedom and no speech task.

**Shitov, D. (2020).** Computational Speech Acquisition for Articulatory Synthesis. PhD thesis, RMIT University. DOI [10.25439/rmt.27601737](https://doi.org/10.25439/rmt.27601737). *Read: abstract and a few passages.* A control policy and a forward model are learned together for vowel-to-vowel imitation.

**Review.** Pagliarini, S., Leblois, A., Hinaut, X. (2021). Vocal Imitation in Sensorimotor Learning Models: A Comparative Review. *IEEE Transactions on Cognitive and Developmental Systems* 13(2), 326–342. DOI [10.1109/TCDS.2020.3041179](https://doi.org/10.1109/TCDS.2020.3041179). *Read: abstract only* (the HAL copy is behind a bot check). It compares models of vocal learning by their sensory system, their motor control and their learning framework.

### 5.4 Often cited as articulatory, but the sound comes from a neural network

These papers matter for the wording of the report. Several call their synthesiser "articulatory" or even "physical", but the sound is produced by a network trained on recordings.

- **Beguš, G., Zhou, A., Wu, P., Anumanchipalli, G. K. (2023).** Articulation GAN: Unsupervised modeling of articulatory learning. *ICASSP 2023*, [arXiv:2210.15173](https://arxiv.org/abs/2210.15173). *Read: full text.* A generator learns to output 12 articulator channels and voicing. What the paper calls the physical model is a pre-trained network that maps articulator recordings to sound. Trained on eight words; one phonetician judged 143 of 200 outputs (72 %) intelligible, against 174 of 200 (87 %) for a network that generates sound directly. No text input, no sentences.
- **Anand, A., Guo, C., Cho, C. J., Lian, J., Anumanchipalli, G. (2025).** Teaching machines to speak using articulatory control. [arXiv:2510.05619](https://arxiv.org/abs/2510.05619). *Read: full text.* Reinforcement learning with one policy for each of six syllables and the neural decoder SPARC. One listener transcribed three of the six correctly. Sentences are named as future work.
- **Lavechin, M., Hueber, T. (2025).** From perception to production: how acoustic invariance facilitates articulatory learning in a self-supervised vocal imitation model. *EMNLP 2025*, 23852–23863. *Read: full text.* Imitation of French speech through a network trained on one speaker's articulator recordings. Whisper-small word error rate is 15 % with the best input features. There is no babbling.
- **Georges, M.-A., Lavechin, M., Schwartz, J.-L., Hueber, T. (2024).** Decode, Move and Speak! Self-supervised Learning of Speech Units, Gestures, and Sound Relationships Using Vocal Imitation. *Computational Linguistics* 50(4), 1345–1373. DOI [10.1162/coli_a_00532](https://doi.org/10.1162/coli_a_00532). *Read: in part.* Thirty listeners identified 95 % of isolated vowels but only 49 % of consonants between vowels; the synthesiser driven by real articulator data reached 90 % and 55 %.
- **McGhee, C., Knill, K., Gales, M. (2024).** Highly Intelligible Speaker-Independent Articulatory Synthesis. *Interspeech 2024*, 3375–3379. DOI [10.21437/Interspeech.2024-1160](https://doi.org/10.21437/Interspeech.2024-1160). *Read: full text.* Word error rate 6.6 % on held-out speakers of the training corpus and 39.8 % on another corpus. The introduction puts earlier neural and physical synthesisers at "around 20 %" for real or hand-made articulatory input.
- **Bandekar, J., Watanabe, S., Ghosh, P. K. (2026).** Articulatory Source-Filter TTS: Physically Grounded Control through Vocal Tract Kinematics. [arXiv:2610.00735](https://arxiv.org/abs/2610.00735). *Read: in part.* Text to predicted articulator movements to a neural vocoder; word error rate 5.53 % on LibriTTS test-clean.
- **Lee, J., Foley, S., Lertpetchpun, T., Huang, K., Lee, Y., Feng, T., Goldstein, L., Byrd, D., Narayanan, S. (2025).** ARTI-6: Towards Six-dimensional Articulatory Speech Encoding. [arXiv:2509.21447](https://arxiv.org/abs/2509.21447) (version 2, 2026). *Read: in part.* Six features taken from MRI films drive a neural vocoder. Word error rate 12.5 % on LibriTTS-R test-clean (Whisper large-v3), against 3.4 % for the recordings.
- **Li, S., Shinozaki, T. (2026).** Synchronized Three-Dimensional Vocal-Tract Motion for Speech Synchronization via Joint-Embedding Predictive Architecture Alignment. [arXiv:2607.11772](https://arxiv.org/abs/2607.11772). *Read: full text.* The reported 8.33 % word error rate belongs to a separate carrier recording and not to sound made by the vocal tract model. It should not be quoted as an articulatory synthesis result.
- **Ribeiro, V., Laprie, Y. (2026).** Evaluating Speech Articulation Synthesis with Articulatory Phoneme Recognition. *EUSIPCO 2026*, [arXiv:2605.20920](https://arxiv.org/abs/2605.20920). *Read: full text.* A phoneme recogniser that works on tongue and lip contours; no sound is synthesised.

### 5.5 A useful negative result

**Zang, Y., Mohapatra, D. R., Leistikow, R., Cook, P. R. (2026).** Convolutional VocalTrax: Replacing Backpropagation Through Time with Convolution in Differentiable Articulatory Synthesis. [arXiv:2611.17181](https://arxiv.org/abs/2611.17181). *Read: full text.* Recorded digits were copied through a Kelly–Lochbaum tube model (Pink Trombone, 44 segments) by gradient descent on spectra. A digit classifier recognised 86.7 % of the real recordings, 14.5 % of the copies and 10.0 % (chance) for an earlier system. Matching spectra through a waveguide did not give intelligible speech. This agrees with Xu et al. (2024), where a recogniser as listener was much better than spectral matching.

### 5.6 Not verified: "blabber" on GitHub

Two searches returned the repository `danielzhang122/blabber`. According to the search engine's summary, an agent learns speech sounds with a simulated vocal tract, chains them into sentences and uses a phoneme recogniser as its listener. The summary mentions ratings on six unseen sentences and phoneme error rates on unseen sentences. In kind it is the nearest project to the present one.

**I have not opened it, so I do not repeat any of its figures as facts.** The page was not reachable from this session. I asked to attach the repository to the session for reading only. The session's automatic permission check (auto mode) blocked that request and gave "Undermining Oversight" as the category. I did not look for another way to its contents. (An automatic check of all links in this file also requested the page's address at the end. It was refused as well, and nothing was read.)

*Recommendation.* Somebody should read https://github.com/danielzhang122/blabber directly before the report makes any claim of novelty.

### 5.7 What this means for the report (my inference)

- Do not claim the first unpractised sentences from a physical vocal tract. TensorTract (2023) has phoneme input, and Krug et al. (2021) have text input. For English text there is at least the `covtl-pipeline` program, although without any published test.
- A defensible claim is narrower: a recogniser as listener, carried from babbling to unpractised *sentences* in English, with self-oscillating vocal folds. State the number of searches, and mention blabber once somebody has read it.
- For comparison, quote the word error rate next to the recogniser's name and next to its score on natural speech, as the papers above do. The same system (TensorTract2) scored between 13 % and 50 % depending on the test.
- Expect the recogniser to be gamed. Krug et al. (2023, TASLP) found a 22-point gap between their lowest-loss and hand-picked results, and TensorTract3 degraded when it exploited its frozen model. A second recogniser that is never used in training, plus a few human listeners, would guard against this.
- A child-sized or monkey-sized tract may be misjudged by a recogniser trained on adults (Zurbuchen 2016; Xu et al. 2024 also got lower scores for child tracts). A low score there may reflect the listener and not the speaker.

## 6. Jordan and Rumelhart (1992): learning with a distal teacher

Jordan, M. I., Rumelhart, D. E. (1992). Forward Models: Supervised Learning with a Distal Teacher. *Cognitive Science* 16(3), 307–354. DOI [10.1207/s15516709cog1603_1](https://doi.org/10.1207/s15516709cog1603_1).
*Read: abstract only (from OpenAlex). The full text was not obtainable: the publisher refuses scripts and the free copies I found are gone. The description of the method below comes from an earlier paper by the same first author, which I could read.*

**The problem.** Ordinary supervised learning needs the correct output of the network. A learning speaker does not have that. It knows the sound it wanted, and not the muscle commands that would have made it. Jordan calls the desired sound a *distal* target and the commands *proximal* variables. According to the abstract, the paper shows how supervised learning can still be used "in cases in which an unknown dynamical system intervenes between actions and desired outcomes", by means of learned internal models. The abstract says that the approach works with any supervised algorithm that can train multilayer networks.

**The method.** Jordan, M. I., Jacobs, R. A. (1990). Learning to Control an Unstable System with Forward Modeling. *Advances in Neural Information Processing Systems 2* (NIPS 1989), 324–331. [PDF](https://papers.neurips.cc/paper_files/paper/1989/file/84d9ee44e457ddef7f2c4f25dc8fa865-Paper.pdf). *Read: the first three pages, which summarise the approach.*

1. Learn a *forward model*: a network that predicts the outcome of an action. It can often be learned before the controller, because it depends only on the system that is controlled.
2. Keep the controller and the forward model in a chain. Compare the actual outcome with the desired one. Send the error back through the forward model to find out how the action should have been different, and train the controller with that.

In terms of this project, babbling provides the data for step 1 and practice is step 2. That is my reading and not a statement of the paper.

**Use in speech.**

- Howard, I. S., Huckvale, M. A. (2005), "Training a vocal tract synthesiser to imitate speech using distal supervised learning", *SPECOM 2005*, Patras, 159–162. This is the direct application: 300 s of babble on Maeda's synthesiser train a forward network, which is then frozen, and the error is sent back through it. *Read in full by a reviewing agent on 2 January 2027* ([copy at UCL](https://discovery.ucl.ac.uk/id/eprint/74334/)). Xu et al. (2024), Table A1, rate its vowels as good and its consonants as poor.
- **PAULE.** Sering, K., Baayen, R. H. (2024), "Articulatory speech synthesis without phones and gestures?", *ISSP 2024*, DOI [10.21437/issp.2024-2](https://doi.org/10.21437/issp.2024-2). *Read in full by a reviewing agent on 2 January 2027.* A recurrent network learns to predict the log-mel spectrum of VocalTractLab from its control movements. Each word is then planned by gradient descent through that network and tested on the simulator. This is the same mechanism as `learn/inner.py` and `learn/imagine.py`. Differences: single German words; the goal is a target sound or the meaning of the word, here it is the verdict of recognisers on every sound of a text; the folds are geometric, here they oscillate by themselves; the starting movements do not come from babble. The idea is already in Sering and others, [ISSP 2020](https://issp2020.yale.edu/S01/sering_01_05_067_abstract.pdf) (*read*).
- Bailly, G. (1996), *ICSLP 1996*, DOI [10.21437/ICSLP.1996-204](https://doi.org/10.21437/ICSLP.1996-204) (*abstract only*): a babbling phase builds a model of the forward transforms of an articulatory synthesiser.
- DIVA rests on the same idea of a mapping learned from babbling (see section 5.3).
- Rasilo, Jadoul and de Boer (2026; abstract only, see section 5.3) report that learning a forward model beats learning from reward alone as tasks get harder.
- Shitov (2020, p. 41) explains why the inverse mapping should not be learned directly from babble: the outcome of an action is unique, but an outcome can have several causes. He also writes that there had been "no substantial attempts" to use the distal teacher in articulatory synthesis. The paper of Howard and Huckvale (2005) contradicts this, so the remark should not be repeated.

## 7. Fitch, de Boer, Mathur and Ghazanfar (2016): monkey vocal tracts

Fitch, W. T., de Boer, B., Mathur, N., Ghazanfar, A. A. (2016). Monkey vocal tracts are speech-ready. *Science Advances* 2(12), e1600723. DOI [10.1126/sciadv.1600723](https://doi.org/10.1126/sciadv.1600723) ([PMC5148209](https://pmc.ncbi.nlm.nih.gov/articles/PMC5148209/), CC BY-NC 4.0).
*Read: full text and supplement.*

**What it did.** The authors filmed three adult male long-tailed macaques with X-ray video. The model rests on 99 tracings of *one* of them (34 vocalisations, 37 facial expressions, 28 swallowing or chewing movements). From these shapes they computed the formants that this animal could reach.

**What it found.** The reachable range is much larger than the 1969 estimate from a plaster cast. Five synthetic "monkey vowels" were told apart by ten human listeners in 90 to 98 % of comparisons (mean error 7 %). No shape close to a human /i/ was observed. The authors conclude that the limit on monkey speech is in the brain and not in the anatomy.

### Is there usable numeric data?

**No tables.** The supplement is a three-page PDF with two figures, plus two sound files. The paper says that additional data may be requested from the authors. Two web searches and one database query found no public dataset of macaque area functions elsewhere.

Numbers that are printed in the text:

| Quantity | Value |
|---|---|
| Mean length of the vocal tract | 11.4 cm |
| Length used when comparing with a woman | 14 cm |
| Area from midsagittal distance d (cm) | 1.75 · d^1.4 cm², the same along the whole tract, plus 0.1 cm² (fitted to MRI of another monkey of the same species) |
| Smallest area | 0.138 cm² |
| Nasal port | Closed in all computations |

**One area function, which I digitised.** Fig. 1C plots the area function of one shape, an open-mouth threat face. I read it from the largest embedded image with a script. It has 32 sections of 0.3387 cm, 10.84 cm in total. From the glottis to the lips, in cm²:

0.593, 0.719, 0.563, 0.423, 0.423, 0.366, 0.211, 0.146, 0.116, 0.141, 0.119, 0.179, 0.250, 0.381, 0.521, 0.719, 0.961, 1.234, 1.500, 1.750, 2.000, 2.256, 2.516, 2.772, 3.000, 3.219, 3.478, 3.819, 4.203, 4.461, 4.461, 4.373

- *Accuracy.* The reading error is about ±0.02 cm². The smallest value reads 0.116, slightly below the 0.138 that the text gives as the minimum.
- *Check.* A tube simulation of these numbers gives resonances at 1075, 2005 and 4215 Hz. The response plotted in Fig. 1D of the paper has peaks at 1100, 2068 and 4201 Hz. This agreement needs a small radiation correction (0.3 times the lip radius). With the usual value of 0.6 the second resonance comes out about 10 % too low.
- *Limits.* This is one shape of one animal, read from a picture. It is not data supplied by the authors. Fig. 2 shows twelve extreme shapes, but only as small drawings, and I did not digitise them.

Files: `/home/user/work/data/macaque/fitch2016_fig1c_area_function_digitised.csv`, the complete article package in `/home/user/work/data/macaque/pmc_package/`, and the extracted figures in `/home/user/work/data/macaque/figures/`.

More animals: Fitch, W. T. (1997), Vocal tract length and formant frequency dispersion correlate with body size in rhesus macaques, *JASA* 102(2), 1213–1222, DOI [10.1121/1.421048](https://doi.org/10.1121/1.421048), measured 23 animals of various sizes from radiographs. *Read: abstract only, which gives no lengths.*

### Published criticism

- Lieberman, P. (2017), Comment on "Monkey vocal tracts are speech-ready", *Science Advances* 3(7), e1700442, DOI [10.1126/sciadv.1700442](https://doi.org/10.1126/sciadv.1700442) (*read in part*): the monkey still cannot produce the vowels [i], [u] and [a], so its speech would be less robust than ours.
- Fitch et al. (2017), Response to Lieberman, *Science Advances* 3(7), e1701859, DOI [10.1126/sciadv.1701859](https://doi.org/10.1126/sciadv.1701859) (*read in part*): they never observed these vowels, which does not show that they are impossible, and the model comes very close to [a]. The range is eight times larger than the 1969 estimate, and five distinguishable vowels are the most common number in human languages.
- Boë, L.-J., and eight co-authors (2019), Which way to the dawn of speech?, *Science Advances* 5(12), eaaw3916, DOI [10.1126/sciadv.aaw3916](https://doi.org/10.1126/sciadv.aaw3916) (*read in part*), accept the result. They add that the same conclusion had been reached more than ten years earlier from simulations.
- Ekström, A. G. (2024), A theory that never was, *Biolinguistics* 18, DOI [10.5964/bioling.14285](https://doi.org/10.5964/bioling.14285) (*abstract only*), answers Boë et al.: the claim that speech is impossible without a low larynx was never widely held. The argument was about a *larger range* of sounds.

## 8. Story, Titze and Hoffman (1996): area functions from MRI

Story, B. H., Titze, I. R., Hoffman, E. A. (1996). Vocal tract area functions from magnetic resonance imaging. *Journal of the Acoustical Society of America* 100(1), 537–554. DOI [10.1121/1.415960](https://doi.org/10.1121/1.415960).
*Read: abstract only. The numbers come from the first author's own software package, see below.*

The paper gives the area functions of 18 speech sounds of one man: 12 vowels, 3 nasals and 3 stops. The abstract warns that the shapes held in the scanner look "somewhat centralized" compared with normal speech.

### 8.1 The vowel table: found and saved

**Source.** I found no copy in a public GitHub repository (one search). The numbers are in *LeTalker 1.22*, a program that Brad Story distributes on [his laboratory's site](https://sites.arizona.edu/sapl/research/le-talker/). The web page says that its vocal tract shapes are "area functions published in Story, Titze, and Hoffman (1996)". The file `bs_origvowels.mat` in the package carries a note that says the same.

**File.** `/home/user/work/data/story1996.csv`. Ten vowels plus a modified /u/, 44 sections each, in cm². Section 1 is just above the glottis and section 44 is at the lips. The first three lines are comments that state the source.

**Limits.**

- I could not compare the values with the tables printed in the journal.
- The file does not give the section lengths. The program uses 0.3968 cm for every vowel (17.46 cm in total). The real speaker had a different length for each vowel.
- The nasals and stops of the paper are not in the file.
- *Terms.* The package allows the code to be used as a starting point for further development, with credit.

### 8.2 A compact model of the same speaker, and of children

Two later papers by Story describe each shape with two numbers, q1 and q2. The diameter at section x is

D(x) = Ω(x) + q1 φ1(x) + q2 φ2(x), and the area is π D(x)²/4,

where Ω is the neutral shape and φ1 and φ2 are fixed curves.

**Story, B. H. (2005).** A parametric model of the vocal tract area function for vowel and consonant simulation. *JASA* 117(5), 3231–3254. DOI [10.1121/1.1869752](https://doi.org/10.1121/1.1869752). [Author copy](https://sites.arizona.edu/sapl/files/2023/10/story_jasa2005-1.pdf).
*Read: in part (tables, appendices, nomenclature; the rest scanned).* It adds area functions of /f θ s ʃ/ from the same man and the same scanning session, with the warning that the narrow constrictions are poorly resolved.

**Warning: Table IV of this paper is wrong as printed.** This table gives q1 and q2 for each vowel.

- *Observation.* The printed values do not reproduce the vowels. I computed the diameters from the model and correlated them with the diameters of the 1996 vowels. The correlation is as low as 0.51 for /ʊ/ and 0.54 for /ʌ/ (range 0.51 to 0.95), and the typical error in diameter is 0.25 to 0.67 cm. If the same twenty numbers are read column by column instead of row by row, the correlation is 0.86 to 0.98 and the error 0.13 to 0.30 cm.
- *Cross-check.* The re-ordered values agree closely with Table II of the 2018 paper, with one exception. For /ɛ/ the second number is 0.331, against 1.22 in the 2018 paper and 1.45 in my own least-squares fit.
- *Interpretation (mine).* The numbers were set in the wrong order by the printer. I did not find a published correction.
- *Recommendation.* Use the 2018 values. The file `/home/user/work/data/story/story2005_q.csv` keeps both the re-ordered and the printed values of 2005.

**Story, B. H., Vorperian, H. K., Bunton, K., Durtschi, R. B. (2018).** An age-dependent vocal tract model for males and females based on anatomic measurements. *JASA* 143(5), 3079–3102. DOI [10.1121/1.5038264](https://doi.org/10.1121/1.5038264). [Author copy](https://sites.arizona.edu/sapl/files/2023/10/Story_Vorperian_etal_2018-1.pdf).
*Read: in part (method, growth equations, all tables).* It scales the model of the adult man to other ages, using CT scans of 112 children and 20 adults. The tables give Ω, φ1 and φ2 for 44 sections, for males and females at 0, 4, 8 and 12 years and for adults. **This is the most useful source for a child-sized tract.**

| Speaker | Section length (cm) | Total length (cm) |
|---|---|---|
| Man | 0.400 | 17.6 |
| Woman | 0.353 | 15.5 |
| Boy, 4 years | 0.264 | 11.6 |
| Girl, 4 years | 0.259 | 11.4 |
| Boy, 8 years | 0.296 | 13.0 |
| Girl, 8 years | 0.288 | 12.7 |

(Total length is 44 times the section length.)

Vowel settings, the same for all ages (Table II of the paper):

| Vowel | q1 | q2 | Vowel | q1 | q2 |
|---|---|---|---|---|---|
| i | −5.10 | 0.88 | ɑ | 3.86 | 1.35 |
| ɪ | −2.57 | 0.93 | ɔ | 3.47 | −0.45 |
| ɛ | −1.07 | 1.22 | o | 0.00 | −2.69 |
| æ | 0.66 | 2.22 | ʊ | 1.68 | −1.87 |
| ʌ | 2.55 | 0.10 | u | −3.48 | −1.70 |

*Check.* With these numbers the diameters of the adult male model correlate with those of the 1996 vowels at 0.90 to 0.98, with a typical error of 0.15 to 0.30 cm. The model is therefore a smoothed version of the measured shapes and not an exact copy. The minus signs vanish when the text is extracted with `pdftotext`; I confirmed them on the rendered page.

Files in `/home/user/work/data/story/`: `story2018_modes.csv`, `story2018_q.csv`, `story2005_modes.csv`, `story2005_q.csv`, `story2005_fricatives.csv`. In `story2018_q.csv` the vowels are written i, ih (ɪ), eh (ɛ), ae (æ), ah (ʌ), aa (ɑ), aw (ɔ), o, uh (ʊ), u.

### 8.3 Vocal fold settings in LeTalker

*Read: the program code.* The program implements the three-mass model of Story and Titze (1995) in the later form of Titze and Story (2002), with these settings: rest length 1.6 cm (a comment gives 1 cm for a woman), thickness 0.3 cm, stiffness (shear modulus) of cover and body 5,000 dyn/cm² each, tissue density 1.04 g/cm³, damping ratios 0.1 for the lower mass, 0.6 for the upper mass and 0.1 for the body, and lung pressure 7,840 dyn/cm² (784 Pa). The wave loses a factor of 1 − 0.005/√A in each section, with A in cm². The trachea has 32 sections; a comment describes it as a tube of 1.5 cm² that narrows to 0.3 cm² just below the glottis.

This is a second, independent set of parameters for folds that oscillate by themselves, next to those of sections 2 and 3.3.

## 9. Child and adult dimensions

**Short answer.** At four to six years the vocal tract is about 11.4 to 12.3 cm long. This is 66 to 71 % of a man's and 73 to 80 % of a woman's. The pharynx takes up just under one third of that length, against 0.39 in a man. The vibrating part of the vocal folds is about 4 to 7 mm long, against 8 to 12 mm in women and 12 to 18 mm in men. Boys and girls differ by only 1 to 2 % in tract length at this age.

### 9.1 Vocal tract length

| Age | Boys and men, curve in Vorperian et al. 2009 | Girls and women, the same | Boys and men, Story et al. 2018 | Girls and women, the same |
|---|---|---|---|---|
| 4 years | 11.75 cm | 11.57 cm | 11.63 cm | 11.38 cm |
| 5 years | 12.07 | 11.92 | 11.98 | 11.75 |
| 6 years | 12.32 | 12.18 | 12.32 | 12.07 |
| 12 years | 14.07 | 13.67 | 14.51 | 13.84 |
| Adult | 17.44 (at 18 years) | 15.27 (at 18 years) | 17.6 (SD 0.89; aged 18 to 25) | 15.6 (SD 1.14; aged 18 to 25) |

The values for 2009 are my readings of the fitted curves in the figures, made with a script; the reading error is about 0.02 cm. The paper prints no table by age. The values for 2018 are printed in the paper (Table I and p. 3085). The two studies come from the same research group and are not fully independent.

### 9.2 Pharynx against mouth

| | Boy, 4 | Boy, 6 | Man | Girl, 4 | Girl, 6 | Woman |
|---|---|---|---|---|---|---|
| Pharynx: vertical distance, glottis to the level of the mouth cavity (cm) | 3.73 | 3.73 | 6.84 | 3.56 | 3.63 | 4.90 |
| Mouth: horizontal distance, incisors to the line above the glottis (cm) | 5.25 | 5.32 | 5.96 | 5.27 | 5.35 | 6.17 |
| Pharynx divided by tract length (my division) | 0.32 | 0.30 | 0.39 | 0.31 | 0.30 | 0.32 |

(Read from the curves of Vorperian et al. 2009; the adult values are those at 18 years.)

The male pharynx grows by more than 80 % between six and eighteen years. The mouth grows by about one eighth. This is why a man's tract is not an enlarged copy of a child's tract. Story et al. (2018) give the same information as landmark positions, as fractions of the tract length measured from the glottis:

| | Tip of the epiglottis | Border of hard and soft palate | Back of the lips |
|---|---|---|---|
| Boy, 4 years | 0.224 | 0.534 | 0.895 |
| Girl, 4 years | 0.211 | 0.531 | 0.908 |
| Man | 0.264 | 0.599 | 0.918 |
| Woman | 0.241 | 0.567 | 0.909 |

**A finding that points the other way for vowels.** Turner et al. (2009) examined the formants of men, women and children in older published data. For a given vowel the pattern of the first three formants is "essentially fixed on a log-frequency axis" and moves down as the tract gets longer. The authors conclude that speakers adjust the shape of the tract as they grow, so that each vowel keeps its pattern.

*Recommendation (mine).* For the *anatomy* of a child-sized simulation, use the four-year-old shapes of section 8.2 and not a uniformly shortened adult. For the *vowel targets* of the child, adult formants multiplied by the ratio of the lengths are a reasonable first approximation (17.6 cm / 11.6 cm, a factor of about 1.5 for a boy of four).

### 9.3 Sources for the vocal tract

- **Fitch, W. T., Giedd, J. (1999).** Morphology and development of the human vocal tract: A study using magnetic resonance imaging. *JASA* 106(3), 1511–1522. DOI [10.1121/1.427148](https://doi.org/10.1121/1.427148). *Read: abstract only; the full text was not found in two searches.* MRI of 129 people aged 2 to 25 years. Tract length follows body size. Differences between the sexes in length and in the proportion of mouth to pharynx are absent in children and appear at puberty.
- **Turner, R. E., Walters, T. C., Monaghan, J. J. M., Patterson, R. D. (2009).** A statistical, formant-pattern model for segregating vowel type and vocal-tract length in developmental formant data. *JASA* 125(4), 2374–2386. DOI [10.1121/1.3079772](https://doi.org/10.1121/1.3079772) ([PMC2824129](https://pmc.ncbi.nlm.nih.gov/articles/PMC2824129/)). *Read: in part.* Section I B analyses the individual measurements of Fitch and Giedd (1999) again. Relative to total length, the pharynx grows and the mouth shrinks. For the same total length, male and female speakers have the same proportions. The paper prints no table of lengths.
- **Vorperian, H. K., Kent, R. D., Lindstrom, M. J., Kalina, C. M., Gentry, L. R., Yandell, B. S. (2005).** Development of vocal tract length during early childhood: A magnetic resonance imaging study. *JASA* 117(1), 338–350. DOI [10.1121/1.1835958](https://doi.org/10.1121/1.1835958). [Author copy](https://pages.stat.wisc.edu/~yandell/doc/2005/66.JAcousSocAmer.pdf). *Read: in part (results).* 63 children from birth to 6 years 9 months and 12 adults. Average length 11.4 cm at six years, about 75 % of the adult value; no difference between boys and girls. *Note:* the text also gives 8.3 cm at 18 months, while the growth equation in its Table I gives 9.4 cm for that age. I would trust the equation and the later papers.
- **Vorperian, H. K., Wang, S., Chung, M. K., Schimek, E. M., Durtschi, R. B., Kent, R. D., Ziegert, A. J., Gentry, L. R. (2009).** Anatomic development of the oral and pharyngeal portions of the vocal tract: An imaging study. *JASA* 125(3), 1666–1678. DOI [10.1121/1.3075589](https://doi.org/10.1121/1.3075589) ([PMC2669667](https://pmc.ncbi.nlm.nih.gov/articles/PMC2669667/)). [Author copy](https://pages.stat.wisc.edu/~mchung/papers/vorperian.JASA.2009.pdf). *Read: full text; values read from figures.* 605 images (307 MRI, 298 CT) from birth to 19 years. Differences between the sexes in total length become visible after 12 years. Some parts differ earlier; the horizontal length does so from about four years.
- **Story et al. (2018):** see section 8.2.
- **Barbier, G., Boë, L.-J., Captier, G., Laboissière, R. (2015).** Human vocal tract growth: A longitudinal study of the development of various anatomical structures. *Interspeech 2015*, 364–368. DOI [10.21437/Interspeech.2015-156](https://doi.org/10.21437/Interspeech.2015-156). *Read: in part.* 966 X-ray images of 68 people followed from 1 month to 25 years. It found no differences between the sexes before puberty, which disagrees with the 2009 paper on the details.

### 9.4 Vocal fold length

"Membranous" is the front part that vibrates. The total length includes the cartilage at the back. A simulation needs the membranous length.

| Source | Method | Newborn or infant | 4 to 6 years | Women | Men |
|---|---|---|---|---|---|
| Kurita 1988, membranous | 122 larynges after death | 1.3 to 2 mm | 4 to 7 mm (five larynges) | 8 to 12 mm | 12 to 18 mm |
| Kurita 1988, total | the same | 2.5 to 3 mm | 6 to 9 mm (five larynges) | 10 to 15 mm | 15 to 21 mm |
| Rogers et al. 2014, membranous | 205 living patients | 4.4 (F), 4.9 (M) mm below one year | about 7 mm (my interpolation) | 12.3 mm at 17 years | 14.0 mm at 17 years |
| Zhang 2021, values chosen for simulation | citing Titze 1989 and others | | 6 mm for "about 8–10 years" | 10 mm | 17 mm |

- **The two measurements disagree for small children.** Living patients give longer folds than larynges after death: more than twice as long in the first year (although "newborn" and "below one year" are not the same group) and about 2 mm longer at five years. The methods differ, and I cannot say which is right for a speaking child. For a five-year-old, 5 to 7 mm is a defensible choice.
- *Kurita, S. (1988).* Growth, Development and Aging of the Vocal Fold. *Japan Journal of Logopedics and Phoniatrics* 29(2), 185–193. [PDF](https://www.jstage.jst.go.jp/article/jjlp1960/29/2/29_2_185/_pdf). *Read: English abstract, figures, part of the Japanese text.* The adult and newborn ranges are printed. The values at 4 to 6 years are my readings of single points in the figures. No difference between the sexes up to nine years (p. 187). The layered structure is not finished: the vocal ligament is absent at birth, immature at 1 to 4 years, and the layers separate between 6 and 12 years.
- *Rogers, D. J., Setlur, J., Raol, N., Maurer, R., Hartnick, C. J. (2014).* Evaluation of true vocal fold growth as a function of age. *Otolaryngology–Head and Neck Surgery* 151(4), 681–686. DOI [10.1177/0194599814547489](https://doi.org/10.1177/0194599814547489). *Read: abstract only.* The membranous part grows by about 0.5 mm per year.
- *Titze, I. R. (1989).* Physiologic and acoustic differences between male and female voices. *JASA* 85(4), 1699–1707. DOI [10.1121/1.397959](https://doi.org/10.1121/1.397959). *Read: abstract only.* The fundamental frequency depends mainly on the membranous length; the factor between men and women is 1.6. A second factor of 1.2, for overall larynx size, applies to air flow and power.
- *Zhang, Z. (2021).* Contribution of laryngeal size to differences between male and female voice production. *JASA* 150(6), 4511–4521. DOI [10.1121/10.0009033](https://doi.org/10.1121/10.0009033). [Author copy](https://www.surgery.medsch.ucla.edu/spl/papers/2021JASA12.pdf). *Read: in part.* It is also useful for the other dimensions. For child, woman and man it uses a vertical thickness of 1, 2 and 3 mm and a body depth of 4, 6 and 8 mm, with a cover of 1 mm for all.

## 10. Nasal tract and sinuses

### The original papers

- **Dang, J., Honda, K., Suzuki, H. (1994).** Morphological and acoustical analysis of the nasal and the paranasal cavities. *JASA* 96(4), 2088–2100. DOI [10.1121/1.410150](https://doi.org/10.1121/1.410150). *Read: abstract only.* MRI of seven people during quiet breathing, five of them also during nasal consonants. The middle part of the nose was much narrower than in the older data of House and Stevens (1956) and Fant (1970). Those came from cadavers, where the mucous membrane is missing or dried out. A drug that shrinks the membrane made the wide cavity appear in living people too. Differences between the left and the right passage can add extra pairs of resonances and antiresonances.
- **Dang, J., Honda, K. (1996).** Acoustic characteristics of the human paranasal sinuses derived from transmission characteristic measurement and morphological observation. *JASA* 100(5), 3374–3383. DOI [10.1121/1.416978](https://doi.org/10.1121/1.416978). *Read: abstract only.* Three people. The sphenoid, maxillary and frontal sinuses each add their own antiresonance. Four Helmholtz resonators model them.

### Numbers, from a secondary source

Birkholz (2005; see section 3.4), Tables 2.3 and 2.4, p. 38, credits its data to these two papers. *Read: checked on the rendered page. The original papers were not accessible, so I could not compare.*

**Tube.** 19 sections of 0.6 cm, 11.4 cm in total. Section 0 is at the velum and section 18 is the nostrils.

| Section | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Area (cm²) | 1.63 | 2.07 | 2.72 | 3.59 | 4.24 | 3.26 | 3.04 | 3.04 | 2.72 | 2.5 |
| Perimeter (cm) | 6.67 | 7.33 | 8.00 | 8.00 | 8.00 | 9.33 | 14.67 | 22.67 | 24.67 | 25.33 |

| Section | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|---|---|
| Area (cm²) | 2.39 | 2.39 | 1.85 | 0.76 | 1.41 | 1.74 | 1.30 | 1.74 | 0.76 |
| Perimeter (cm) | 24.67 | 26.67 | 18.67 | 6.67 | 12.00 | 12.00 | 9.33 | 8.00 | 6.67 |

When the velum moves, Birkholz gives section 0 the area of the opening and interpolates sections 1 to 3 up to section 4. The perimeter matters: in the middle of the nose (sections 8 to 11) it is four to five times that of a round tube of the same area, so losses at the walls are high.

**Sinuses, as Helmholtz resonators.**

| | Left sphenoid | Right sphenoid | Maxillary | Frontal |
|---|---|---|---|---|
| Volume (cm³) | 11.3 | 6.8 | 33 | 6.2 |
| Neck length (cm) | 0.3 | 0.3 | 0.45 | 1.0 |
| Neck area (cm²) | 0.185 | 0.185 | 0.145 | 0.11 |
| Distance of the opening from the nostrils (cm) | 6.5 | 6.5 | 5.0 | 4.0 |
| Resonance (Hz) | 1305 | 1682 | 552 | 749 |
| Bandwidth (Hz) | 188 | 216 | 108 | 124 |
| Joins the far end of section | 8 | 9 | 11 | 12 |

*Check.* The Helmholtz formula with a speed of sound of 351 m/s gives 1305, 1682, 552 and 744 Hz from these dimensions, so the table is consistent. For the walls of the sinuses Birkholz uses a resistance of 65,000 kg/(m² s), which is eight times that of the vocal tract, with the same mass and stiffness.

Files: `/home/user/work/data/nasal/nasal_tract.csv` and `/home/user/work/data/nasal/paranasal_sinuses.csv`.

### Two further sources

- **Pruthi, T., Espy-Wilson, C. Y., Story, B. H. (2007).** Simulation and analysis of nasalized vowels based on magnetic resonance imaging data. *JASA* 121(6), 3858–3873. DOI [10.1121/1.2722220](https://doi.org/10.1121/1.2722220). [Author copy](https://sites.arizona.edu/sapl/files/2023/10/Pruthi_2007-1.pdf). *Read: in part.* Nose, maxillary and sphenoid sinuses of one American man. The areas appear only in plots, so there is no independent table to compare with. The images were taken after a decongestant spray. In view of the finding of Dang et al. (1994), I expect these areas to be larger than in a normal nose (my inference). The nasal tract joins the vocal tract 8 cm above the glottis. The maximum opening that the authors allow for /i/ is 3.51 cm². They compare a simple trapdoor at the velum with a gradual version that also takes area away from the mouth cavity, and they use the gradual version for the rest of the paper.
- **Dang, J., Honda, K. (1997).** Acoustic characteristics of the piriform fossa in models and humans. *JASA* 101(1), 456–465. DOI [10.1121/1.417990](https://doi.org/10.1121/1.417990). *Read: abstract only.* Two small side pockets next to the larynx, 1.6 to 2.0 cm deep and 2.1 to 2.9 cm³ in volume, cause deep troughs in the spectrum at 4 to 5 kHz.

## Appendix A. Search log

41 web searches, in the order in which they were made; 11 of them in extended mode. For question 5 there were 16: 9 open-ended ones in extended mode and 7 look-ups of particular papers. I also followed the reference lists of the main papers, the lists of papers that cite six of them (in OpenAlex), and the publication list of the VocalTractLab group.

| No. | Question | Mode | Query |
|---|---|---|---|
| 1 | 3 | standard | Birkholz "two-mass model" triangular glottis "breathy, normal, and pressed" phonation Interspeech 2011 pdf |
| 2 | 4 | standard | Dresden Vocal Tract Dataset figshare Birkholz "Printable 3D vocal tract shapes from MRI data" download |
| 3 | 5 | standard | van Niekerk Xu Gerazov Krug Birkholz "Simulating vocal learning of spoken language: Beyond imitation" word error rate VocalTractLab |
| 4 | 5 | standard | Krug Birkholz vocal learning articulatory synthesis guided by automatic speech recognition phoneme recognition VocalTractLab self-supervised |
| 5 | 5 | extended | articulatory synthesis VocalTractLab reinforcement learning babbling learn to speak sentences word error rate 2024 2025 |
| 6 | 5 | extended | text-to-speech with a physical vocal tract simulator VocalTractLab neural network open-vocabulary intelligibility word error rate Whisper articulatory TTS 2025 |
| 7 | 5 | standard | Krug "Self-Supervised Solution to the Control Problem of Articulatory Synthesis" TensorTract Interspeech 2023 pdf intelligibility |
| 8 | 5 | standard | Krug Wagner Birkholz Stich "Precisely Controllable Neural Speech Synthesis" TensorTract2 ICASSP 2025 word error rate |
| 9 | 5 | standard | "TensorTract3" "Pushing the Limits of Articulatory Speech Synthesis" Krug Wagner Birkholz Stich ESSV 2026 |
| 10 | 5 | extended | agent learns to speak from babbling using physical vocal tract synthesizer with speech recognizer reward, generalizes to novel sentences, text-to-articulation policy, 2025 2026 |
| 11 | 5 | extended | Pink Trombone OR "VocalTractLab" reinforcement learning text-to-speech control intelligible words sentences phoneme recogniser reward articulatory synthesizer neural policy arXiv |
| 12 | 5 | extended | text-to-speech with VocalTractLab learned motor control "phoneme" to articulatory trajectories neural network open vocabulary sentences intelligibility listeners 2025 OR 2026 articulatory speech synthesis physics-based simulator differentiable end-to-end TTS |
| 13 | 5 | standard | Tourville Guenther "DIVA model" neural theory of speech acquisition and production pdf babbling phase imitation phase Maeda synthesizer speech sound map learning |
| 14 | 5 | extended | self-oscillating vocal fold model neural network controller learns to produce speech reinforcement learning or differentiable physics simulation intelligible sentences vocal tract tube model 2026 arXiv |
| 15 | 5 | extended | model of speech acquisition babbling simulated vocal tract learns whole sentences unseen utterances word error rate Whisper "articulatory synthesizer" "goal-conditioned" OR "amortized" OR "inverse model" 2024 2025 2026 |
| 16 | 2 | standard | Steinecke Herzel 1995 "Bifurcations in an asymmetric vocal-fold model" simplified two-mass model parameters m1 = 0.125 g m2 = 0.025 k1 = 80 kc = 25 c1 = 3k1 d1 = 0.25 Ps = 0.008 r = 0.02 pdf |
| 17 | 2 | standard | "Steinecke and Herzel" two-mass model parameter table "0.125" "0.025" "0.08" "0.008" "0.02" g/ms2 "cm" symmetric vocal fold model equations max(0, 1 - amin/a1) Bernoulli thesis pdf |
| 18 | 7 | standard | macaque vocal tract area function data table midsagittal MRI Macaca numeric vocal tract length rhesus "area function" download dataset |
| 19 | 8 | standard | Story Titze Hoffman 1996 vocal tract area functions table github "area functions" vowels csv OR matlab OR json 0.396825 cm sections /i/ /a/ /u/ Kelly-Lochbaum |
| 20 | 9 | standard | vocal fold length children by age membranous vocal fold length mm 4 years 6 years adult male female Hirano Titze 0.7 mm per year infant 2 mm normative |
| 21 | 9 | standard | Fitch Giedd 1999 vocal tract length age 4 6 years table mean cm children adult men women pharynx oral cavity length "Fitch and Giedd" values |
| 22 | 9 | standard | Fitch & Giedd 1999 "Morphology and development of the human vocal tract" pdf homepage.univie.ac.at tecumseh fitch |
| 23 | 1 | standard | Kelly Lochbaum "Speech synthesis" 1962 Fourth International Congress on Acoustics Copenhagen G42 "Daisy Bell" "Bicycle Built for Two" Kelly Lochbaum Mathews IBM 704 1961 who programmed vocal accompaniment |
| 24 | 6 | standard | Jordan Rumelhart 1992 "Forward models: Supervised learning with a distal teacher" pdf Cognitive Science 16 307-354 |
| 25 | 6 | standard | Jordan Rumelhart "distal teacher" forward models paper full text pdf "distal supervised learning" "convexity problem" edu course reading |
| 26 | 1 | standard | Brad Story "History of Speech Synthesis" chapter Routledge Handbook of Phonetics Kelly Lochbaum 1962 computer simulation vocal tract "Bicycle Built for Two" pdf |
| 27 | 1 | standard | Klatt 1987 history of speech synthesis audio examples list "Kelly" "Gerstman" 1961 first computer-based phonemic synthesis by rule articulatory synthesizer "Ishizaka" festvox klatt record |
| 28 | 1 | standard | Bell Telephone Laboratories "Computer Speech" record 1963 "He Saw the Cat" booklet Kelly Gerstman Lochbaum Mathews "Bicycle Built for Two" vocal tract simulation IBM 7090 liner notes |
| 29 | 1 | standard | Noll "Timeline of Early Computer Music at Bell Telephone Laboratories" Kelly Lochbaum "Bicycle Built for Two" 1961 vocal tract singing Mathews accompaniment |
| 30 | 1 | standard | "Kelly and Lochbaum" 1962 "speech synthesis" vocal tract area functions Fant vowels consonants rules computer simulation reflection coefficients history sections 1961 sang articulatory synthesis review pdf |
| 31 | 5 | extended | articulatory synthesizer agent learns to talk from random babbling then speaks new sentences from text, physics-based vocal tract with vibrating vocal folds, ASR word error rate, arXiv 2026 |
| 32 | 5 | extended | phoneme-to-articulatory-parameter network VocalTractLab OR "Pink Trombone" OR "Maeda" English text-to-speech unseen sentences intelligibility test 2025 2026 TensorTract grapheme input learned gestures |
| 33 | 1 | standard | Kelly Lochbaum "Speech synthesis" Proceedings Fourth International Congress on Acoustics Copenhagen 1962 G42 pdf |
| 34 | 7 | standard | macaque vocal tract area function midsagittal MRI 3D model dataset download Zenodo Dryad OSF Macaca mulatta formants |
| 35 | 6 | standard | Jordan Rumelhart 1992 "Forward models: Supervised learning with a distal teacher" author copy pdf berkeley OR mit |
| 36 | 1 | extended | Kelly Gerstman 1961 "To be or not to be" "Daisy" IBM 7090 OR 704 Bell Laboratories computer speech synthesis by rule formant OR "vocal tract" Lochbaum Mathews who programmed |
| 37 | 1 | standard | "Music from Mathematics" Decca 1962 liner notes "Bicycle Built for Two" "Kelly" "Lochbaum" OR "Lockbaum" "voice" programmed "Mathews" accompaniment IBM 7090 album notes text |
| 38 | 1 | standard | Bell Labs "Synthesized Speech" record insert June 1962 "Computer Speech" Kelly Gerstman Lochbaum "Daisy" "He saw the cat" Vanlenten vocal tract analog computer simulation history |
| 39 | 1 | extended | Carol Lochbaum John Kelly computer singing Daisy "formant" OR "resonance synthesizer" versus "vocal tract" model Gerstman 1961 history correction which synthesizer sang Daisy Bell |
| 40 | 3 | standard | Birkholz Häsner 2026 "Viscous and Kinetic Losses in Transmission-Line Models of the Vocal Tract" pdf viscous resistance power-law cross-sectional area pressure recovery coefficient |
| 41 | 5 | standard | Xu van Niekerk Gerazov Krug Prom-on Birkholz "Learnability of English diphthongs" One dynamic target vs. two static targets VocalTractLab speech recognition listeners accuracy |

*Clusters that I did not search:* singing synthesis with physical models, learning of birdsong, speech prostheses that decode brain signals, and robots with a mechanical vocal tract.

## Appendix B. Reading status of every paper

**Read in full (44).** Anand et al. 2025; Beguš et al. 2023; Berthommier 2026; Birkholz & Häsner 2024; Birkholz & Zhang 2025; Birkholz 2011 (survey); Birkholz 2013; Birkholz et al. 2020 (dataset paper); Birkholz, Kröger & Neuschaefer-Rube 2011; Chen, Lee & Sitzmann 2026; Cámara et al. 2026; Denes 1965; Fitch et al. 2016; Gerazov et al. 2024; Grafé et al. 2026; Huckvale & Howard 2005; Ishizaka & Flanagan 1972 (except a small part); Kelly & Gerstman 1961 (the publication is only an abstract); Krug et al. 2023 (TASLP); Krug et al. 2023 (TensorTract); Krug et al. 2026 (TensorTract3); Krug, Stone & Birkholz 2021; Lavechin & Hueber 2025; Li & Shinozaki 2026; Lucero 1996; McGhee et al. 2024; Murakami et al. 2015; Philippsen 2021; Prom-on et al. 2013; Rasilo & Jadoul 2020; Ribeiro & Laprie 2026; Stone et al. 2020 (poster; not used in the text); Sun, Huang & Wu 2022 (a); Sun, Huang & Wu 2022 (b); van Niekerk et al. 2022; van Niekerk et al. 2023; Vorperian et al. 2009; Weitz et al. 2017; Xu et al. 2022 (Evoc-Learn); Xu et al. 2023 (diphthongs); Xu et al. 2024; Zang et al. 2026; Zhang & Birkholz 2026; Zhang, Huang & Birkholz 2026.

**Read in part (31).** Bandekar et al. 2026; Barbier et al. 2015; Birkholz 2005 (dissertation); Boë et al. 2019; Fitch et al. 2017; Flanagan, Allen & Hasegawa-Johnson 2008; Georges et al. 2024; Gerstman & Kelly 1964 (patent); Guasch et al. 2022; Guasch et al. 2024; Guenther & Vladusich 2012; Howard & Messum 2014; Jordan & Jacobs 1990; Kinahan et al. 2022 (TorchDIVA); Kurita 1988; Lee et al. 2025 (ARTI-6); Lieberman 2017; Meier & Guenther 2023; Prom-on et al. 2014; Pruthi et al. 2007; Robertson et al. 2016; Shitov 2020; Story 2005; Story 2013; Story et al. 2018; Turner et al. 2009; Vorperian et al. 2005; Warlaumont & Finnegan 2016; Zenodo record 23457593 (2026); Zhang 2021; Zurbuchen 2016.

**Abstract only (28).** Birkholz & Häsner 2026; Birkholz et al. 2019; Birkholz et al. 2022; Birkholz et al. 2023; Caren et al. 2024; Dang & Honda 1996; Dang & Honda 1997; Dang et al. 1994; Ekström 2024; Fitch & Giedd 1999; Fitch 1997; Gao et al. 2024; Grouwels et al. 2025; Guenther 1995; Howard & Huckvale 2005 (ZAS Papers); Jordan & Rumelhart 1992; Krug et al. 2025 (TensorTract2); Pagliarini et al. 2021; Rasilo et al. 2026; Rogers et al. 2014; Shibata et al. 2021; Sommer et al. 2012; Steinecke & Herzel 1995; Stone & Birkholz 2024; Story, Titze & Hoffman 1996; Titze 1989; Tourville & Guenther 2011; van Niekerk et al. 2020.

**Abstract only and not used in the sections above, in case they are useful:**

- Caren, M., Chandra, K., Tenenbaum, J. B., Ragan-Kelley, J., Ma, K. (2024). Sketching With Your Voice: "Non-Phonorealistic" Rendering of Sounds via Vocal Imitation. *SIGGRAPH Asia 2024*. DOI [10.1145/3680528.3687679](https://doi.org/10.1145/3680528.3687679). Imitation of everyday sounds with a simulated vocal tract.
- Grouwels, J., Jonason, N., Sturm, B. L. T. (2025). Exploring the Expressive Space of an Articulatory Vocal Modal using Quality-Diversity Optimization with Multimodal Embeddings. *GECCO 2025*, 1362–1370. DOI [10.1145/3712256.3726313](https://doi.org/10.1145/3712256.3726313). Exploration of VocalTractLab for varied sounds.
- Guenther, F. H. (1995). Speech sound acquisition, coarticulation, and rate effects in a neural network model of speech production. *Psychological Review* 102(3), 594–621. DOI [10.1037/0033-295X.102.3.594](https://doi.org/10.1037/0033-295X.102.3.594). The early DIVA model, with a babbling phase.

**Wanted but not read:**

| What | Why not | Question |
|---|---|---|
| Kelly and Lochbaum (1962), both versions | No copy found | 1 |
| Klatt (1987), Review of text-to-speech conversion for English | No open copy found | 1 |
| Story (2019), chapter on the history of speech synthesis | No open copy found | 1 |
| Noll, timeline of computer music at Bell Labs | Page not reachable | 1 |
| Birkholz and Häsner (2026), *IEEE Access*, beyond the abstract | Open access, but the publisher refuses scripts | 3 |
| `danielzhang122/blabber` on GitHub | Request to attach it for reading was blocked (section 5.6) | 5 |
| `tt2-vtl-pipeline` and `vtl-synth` on GitHub | Seen only in search results | 5 |
| Xu et al. (2025), *Speech Communication* 170, 103225 | University copy refused scripts | 5 |
| Steiner, Huang, Fietkau and Birkholz (2025), Neural prosody prediction for German articulatory speech synthesis | Found at the end | 5 |
| SPARC, the neural decoder used by Anand et al. ([arXiv:2406.12998](https://arxiv.org/abs/2406.12998)) | Not a physical model | 5 |
| Story and Titze (1995); Titze and Story (2002): three-mass model and rules for its parameters | No open copy found | 2 |
| Hirano, Kurita and Nakashima (1983), growth of the vocal folds | Book chapter; the later papers of the same group were used | 9 |
| Vorperian et al. (2011); Goldstein (1980) | Not needed after the papers of 2005 and 2009 | 9 |
