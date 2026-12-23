# Sources and fact checks

Every source the report (docs/paper/main.tex) and the viewer page cite was checked on 23 December 2026 by a
workflow of agents: one agent per group of sources looked each fact up, and a second agent re-checked every
fact independently. Each fact below carries the status the second agent gave it and the URL it was read at.
The raw results are in docs/sources_raw.json.

Access: conwaylife.com (LifeWiki, the Life Lexicon, the forums) answered with a Cloudflare challenge (HTTP
403). LifeWiki and the Lexicon were read through the mirror conwaylife.njohnston.ca, whose page footers name
the conwaylife.com revision they copy; the report cites those revisions.

Facts that are not verified, and how the report handles them:
- lifelib "powers Catagolue": unverifiable. Not claimed.
- Ternary Weight Networks: the three-author list (Li, Zhang, Liu) belongs to arXiv version 2 only; version 1 has
  two authors and version 3 five. The report cites version 2 explicitly.
- Upload date of Yannic Kilcher's Minecraft video: unverifiable. The report cites the repository (2021) only.

Usage caveats from the checkers, followed in the report:
- Williams and Peng (1990) describe a variant of truncated backpropagation through time, not its origin; the
  report does not cite them for it.
- Cho et al. (2014) introduced the gated unit; the name "GRU" came later.
- The glider: LifeWiki gives 1969, the Life Lexicon 1970 (the conventional date for objects known when
  Gardner's column appeared).
- The machine uses only Playle's original Snark (variant 0 of data/snarks.json, the top of the Lexicon's
  diagram), Callahan's bistable switch in its original 1994 form, and the splitter drawn in the Lexicon's
  "splitter" entry.

## Life history and computers in Life

### `gardner1970`: Mathematical Games: The fantastic combinations of John Conway's new solitaire game ``life''

- verified: Bibliographic data: Gardner, 'Mathematical Games', Scientific American vol. 223, no. 4, pp. 120-123, October 1970.  
  https://api.crossref.org/works/10.1038/scientificamerican1070-120
- verified: The column's subtitle is 'The fantastic combinations of John Conway's new solitaire game "life"'.  
  https://www.scientificamerican.com/article/mathematical-games-1970-10
- verified: This column introduced Life to a wide public.  
  https://conwaylife.njohnston.ca/wiki/Conway%27s_Game_of_Life
- verified: This column introduced Life to a wide public (corroboration).  
  https://mathworld.wolfram.com/GameofLife.html
- verified: The rule given is birth on exactly 3 neighbours and survival on 2 or 3 (B3/S23).  
  https://www.ibiblio.org/lifepatterns/october1970.html
- verified: The rule is B3/S23 (corroboration).  
  https://conwaylife.njohnston.ca/wiki/Conway%27s_Game_of_Life

### `berlekamp1982`: What is Life?

- verified: Winning Ways for Your Mathematical Plays, Volume 2 ('Games in Particular'), Academic Press, 1982.  
  https://books.google.com/books/about/Winning_Ways_for_Your_Mathematical_Plays.html?id=1PfuAAAAMAAJ
- verified: Publisher place for the 1982 Volume 2.  
  https://archive.org/details/winningwaysforyo02berl
- verified: Chapter 25 is titled 'What Is Life?'.  
  https://www.routledge.com/Winning-Ways-for-Your-Mathematical-Plays-Volume-4/Berlekamp-Conway-Guy/p/book/9781568811444
- verified: Chapter 25, on Life, is in Volume 2 of the 1982 edition.  
  https://mathworld.wolfram.com/GameofLife.html
- verified: The Life chapter spans pp. 817-849 of Volume 2.  
  https://gwern.net/doc/cs/cellular-automaton/1984-gosper.pdf
- verified: The chapter argues that Life is computation universal (by sketching a universal computer).  
  https://conwaylife.njohnston.ca/wiki/URM
- verified: The treatment is a sketch or outline of a proof.  
  https://mathworld.wolfram.com/GameofLife.html
- verified: The construction uses glider streams as signals and eaters.  
  https://www.phil.uu.nl/~iemhoff/College/LogCom/2010/gameoflife.pdf

### `gosper1984`: Exploiting regularities in large cellular spaces

- verified: Gosper (1984), 'Exploiting regularities in large cellular spaces', Physica D 10(1-2): 75-80.  
  https://api.crossref.org/works/10.1016/0167-2789(84)90251-3
- verified: The paper describes memoized quadtrees: a hash mechanism plus 2^n x 2^n macro-cells made of four quadrant pointers and a cached RESULT.  
  https://gwern.net/doc/cs/cellular-automaton/1984-gosper.pdf
- verified: Identical quadrants are shared through the hash (canonical nodes), so cached results are reused.  
  https://gwern.net/doc/cs/cellular-automaton/1984-gosper.pdf
- verified: This algorithm is the one now called HashLife.  
  https://conwaylife.njohnston.ca/wiki/HashLife
- verified: HashLife = quadtrees + memoization, attributed to this paper (corroboration).  
  https://jacobfilipp.com/DrDobbs/articles/DDJ/2006/0604/0604b/0604b.html

### `rendell2016`: Turing Machine Universality of the Game of Life

- verified: Rendell's Turing machine in Life was built in 2000.  
  https://conwaylife.njohnston.ca/wiki/Turing_machine
- verified: Built in 2000 (corroboration).  
  https://conwaylife.njohnston.ca/wiki/URM
- verified: His universal Turing machine dates from 2010.  
  https://conwaylife.njohnston.ca/wiki/Turing_machine
- verified: Universal TM published in 2010 (corroboration).  
  https://api.crossref.org/works/10.1007/978-1-84996-217-9_26
- verified: Book: 'Turing Machine Universality of the Game of Life', Springer, series Emergence, Complexity and Computation, volume 18.  
  https://link.springer.com/book/10.1007/978-3-319-19842-2
- verified: Year printed by Springer: 2016 (not 2015).  
  https://link.springer.com/book/10.1007/978-3-319-19842-2

### `qft2017`: Answer to ``Build a working game of Tetris in Conway's Game of Life''

- verified: A Code Golf Stack Exchange team built a programmable computer in Life that runs Tetris.  
  https://github.com/QuestForTetris/QFT
- verified: Completed in 2017.  
  https://github.com/QuestForTetris/QFT/commits/master
- verified: Completed in 2017 (corroboration; secondary).  
  https://hackaday.com/2017/09/17/building-a-working-game-of-tetris-in-conways-game-of-life
- verified: Question URL: https://codegolf.stackexchange.com/questions/11880/build-a-working-game-of-tetris-in-conways-game-of-life  
  https://i-programmer.info/news/112-theory/11157-tetris-on-game-of-life-a-great-achievement.html
- verified: The assembly language is called QFTASM.  
  https://raw.githubusercontent.com/QuestForTetris/tetris-writeup/master/Overview.md
- verified: The high-level language is called Cogol.  
  https://raw.githubusercontent.com/QuestForTetris/tetris-writeup/master/QFTASM_Cogol.md
- verified: The computer was first built in a multistate rule (VarLife) and then converted to Life with OTCA metapixels.  
  https://raw.githubusercontent.com/QuestForTetris/tetris-writeup/master/VarLife.md
- verified: Conversion from VarLife/metapixels to Life (corroboration).  
  https://raw.githubusercontent.com/QuestForTetris/tetris-writeup/master/AssemblyTranslationFuture.md
- verified: The question was posted on Code Golf Stack Exchange on 18 June 2013 by Joe Z. (added fact)  
  https://tompaton.com/blog/cached/codegolf.stackexchange.com/questions/11880/build-a-working-game-of-tetris-in-conways-game-of-life.html
- verified: The team's multi-part answer was posted in September 2017. (added fact)  
  https://tompaton.com/blog/cached/codegolf.stackexchange.com/questions/11880/build-a-working-game-of-tetris-in-conways-game-of-life.html

### `otcametapixel`: OTCA metapixel

- verified: Built by Brice Due in 2006.  
  https://conwaylife.njohnston.ca/wiki/OTCA_metapixel
- verified: It is a 2048 x 2048 unit cell.  
  https://conwaylife.njohnston.ca/wiki/OTCA_metapixel
- verified: Its period is 35328.  
  https://conwaylife.njohnston.ca/wiki/OTCA_metapixel
- verified: It can be programmed to emulate any Life-like rule.  
  https://conwaylife.njohnston.ca/wiki/OTCA_metapixel
- verified: Date nuance: another LifeWiki page puts construction 'around 2005'.  
  https://conwaylife.njohnston.ca/wiki/Unit_cell
- verified: Contemporary 2006 corroboration of builder, construction period, size, period and programmability. (added fact)  
  https://b3s23life.blogspot.com/2006/09/brice-dues-game-of-life-metapixel.html

## Components and tools

### `lifewikiGlider`: Glider

- verified: LifeWiki credits the discovery of the glider to Richard K. Guy.  
  https://conwaylife.njohnston.ca/wiki/Glider
- verified: LifeWiki gives the year of discovery as 1969, not 1970.  
  https://conwaylife.njohnston.ca/wiki/Glider
- verified: Month: LifeWiki gives no calendar month in its own text. It quotes Conway's biography, which places the discovery late in the fall of 1969.  
  https://conwaylife.njohnston.ca/wiki/Glider
- verified: LifeWiki explains why 1970 is often given: it is a conventional date for early objects.  
  https://conwaylife.njohnston.ca/wiki/Glider
- verified: The Life Lexicon gives 1970 as the year of discovery.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_g.htm

### `lifewikiEater1`: Eater 1

- verified: LifeWiki credits eater 1 (fishhook) to Bill Gosper, 1971.  
  https://conwaylife.njohnston.ca/wiki/Eater_1
- verified: LifeWiki separates two events: several people saw the still life in 1971, and Gosper found late in 1971 that it eats gliders.  
  https://conwaylife.njohnston.ca/wiki/Eater_1
- verified: The name 'fishhook' was suggested by Clement A. Lessner III and William P. Webb.  
  https://conwaylife.njohnston.ca/wiki/Eater_1
- verified: The Life Lexicon also credits Gosper, 1971.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_e.htm

### `lifewikiSnark`: Snark

- verified: The Snark is a stable 90-degree glider reflector found by Mike Playle in 2013. The exact date is 25 April 2013.  
  https://conwaylife.njohnston.ca/wiki/Snark
- verified: The search program Bellman was used to find it.  
  https://conwaylife.njohnston.ca/wiki/Snark
- verified: The Life Lexicon gives the same date, the same use of Bellman, and a repeat time of 43.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm
- verified: Its repeat time is 43 generations.  
  https://conwaylife.njohnston.ca/wiki/Snark
- verified: Repeat time and recovery time name the same quantity.  
  https://conwaylife.njohnston.ca/wiki/Repeat_time
- verified: LifeWiki's recovery-time page treats the two terms as near-synonyms.  
  https://conwaylife.njohnston.ca/wiki/Recovery_time
- verified: Playle announced the Snark on the ConwayLife.com forums on 25 April 2013.  
  https://conwaylife.njohnston.ca/forums/viewtopic.php?p=7843

### `lifewikiCCsemiSnark`: CC semi-Snark

- verified: A semi-Snark is a stable device that emits one output glider for every two input gliders, with a 90-degree turn. That makes it a period doubler.  
  https://conwaylife.njohnston.ca/wiki/Semi-Snark
- verified: The sources describe the semi-Snark as a 'toggle'.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_t.htm
- verified: The (CC) semi-Snark was found by Sergei Petrov in 2013.  
  https://conwaylife.njohnston.ca/wiki/CC_semi-Snark
- verified: The name 'CC semi-Snark' exists. It means the colour-changing semi-Snark, the first one found.  
  https://conwaylife.njohnston.ca/wiki/Semi-Snark
- verified: The CC semi-Snark needs two same-lane input gliders for each output glider. It has 31 cells and a repeat time of 51.  
  https://conwaylife.njohnston.ca/wiki/CC_semi-Snark
- verified: Faster semi-Snarks (semi-cenarks) were found by Tanner Jacobi in November 2017.  
  https://conwaylife.njohnston.ca/wiki/Semi-cenark
- verified: The Life Lexicon gives the same definition.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm
- verified: The Life Lexicon's own CC semi-Snark entry credits Sergei Petrov (this spelling), 1 July 2013.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_c.htm

### `lifewikiBistableSwitch`: Bistable switch

- verified: LifeWiki credits the bistable switch to Paul Callahan, 1994.  
  https://conwaylife.njohnston.ca/wiki/Bistable_switch
- verified: It is a stable device that holds one bit, stored as either a block or a boat.  
  https://conwaylife.njohnston.ca/wiki/Bistable_switch
- verified: Gliders set and reset it.  
  https://conwaylife.njohnston.ca/wiki/Bistable_switch
- verified: A glider sent while the switch is already in the target state passes through and leaves it unchanged.  
  https://conwaylife.njohnston.ca/wiki/Bistable_switch
- verified: The Life Lexicon also credits Paul Callahan, 1994.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_b.htm

### `lexiconSplitter`: Life Lexicon entries ``splitter'' and ``syringe''

- verified: The Lexicon's general definition of a splitter.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm
- verified: The Lexicon's 'splitter' entry describes a splitter as 'a syringe attached to an SE7T14 converter combined with an NW31 converter'.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm
- verified: The syringe was found by Tanner Jacobi in March 2015.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm
- verified: The syringe's repeat time.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex_s.htm

### `golly33`: Golly, version 3.3

- verified: Golly is an open-source, cross-platform Life simulator.  
  https://sources.debian.org/data/main/g/golly/3.3-1/Help/about.html
- verified: Its authors are Andrew Trevorrow, Tom Rokicki and others, together called 'The Golly Gang'.  
  https://sources.debian.org/data/main/g/golly/3.3-1/Help/about.html
- verified: How the work was split between Rokicki and Trevorrow.  
  https://sources.debian.org/data/main/g/golly/3.3-1/Help/credits.html
- verified: Golly was first released in 2005.  
  https://sources.debian.org/data/main/g/golly/3.3-1/Help/changes.html
- verified: Version 3.3 exists and was released in 2019.  
  https://sources.debian.org/data/main/g/golly/3.3-1/Help/changes.html
- verified: bgolly is Golly's command-line program.  
  https://sources.debian.org/data/main/g/golly/3.3-1/docs/ReadMe.html
- verified: Golly is licensed under the GNU GPL.  
  https://sources.debian.org/data/main/g/golly/3.3-1/docs/License.html
- verified: The 1.0 release announcement on SourceForge.  
  https://sourceforge.net/p/golly/news/
- verified: 3.3 is not the latest version.  
  https://sourceforge.net/projects/golly/files/golly/

### `goucherLifelib`: lifelib: A fast C++ library for simulation and manipulation of patterns in cellular automata

- verified: lifelib is a library for simulating cellular automata.  
  https://gitlab.com/api/v4/projects/apgoucher%2Flifelib?license=true
- verified: The README describes it as a collection of simulation algorithms that can be used from Python.  
  https://gitlab.com/apgoucher/lifelib/-/raw/master/README.md
- verified: The author is Adam P. Goucher, and the Python package is called python-lifelib.  
  https://pypi.org/pypi/python-lifelib/json
- verified: lifelib powers apgsearch.  
  https://gitlab.com/apgoucher/lifelib/-/raw/master/README.md
- verified: LifeWiki confirms that apgsearch 4.x and later run on lifelib.  
  https://conwaylife.njohnston.ca/wiki/Apgsearch
- unverifiable: lifelib powers Catagolue.  
  https://conwaylife.njohnston.ca/wiki/Catagolue
- verified: lifelib simulates patterns with HashLife.  
  https://conwaylife.njohnston.ca/wiki/Lifelib

### `silverLifeLexicon`: Life Lexicon

- verified: The original author was Stephen Silver.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex.htm
- verified: The current maintainers are Dave Greene and David Bell, as of the latest release.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex.htm
- verified: LifeWiki's account of the Lexicon's history.  
  https://conwaylife.njohnston.ca/wiki/Life_Lexicon
- verified: The latest release is Release 29 of 2 July 2018.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex.htm
- verified: Copyright and licence.  
  https://conwaylife.njohnston.ca/ref/lexicon/lex.htm
- verified: A working copy is kept on GitHub.  
  https://github.com/dvgrn/life-lexicon

## Machine learning

### `eldan2023tinystories`: TinyStories: How Small Can Language Models Be and Still Speak Coherent English?

- verified: Authors are Ronen Eldan and Yuanzhi Li  
  https://arxiv.org/abs/2305.07759
- verified: Title is 'TinyStories: How Small Can Language Models Be and Still Speak Coherent English?'  
  https://arxiv.org/abs/2305.07759
- verified: Year 2023; identifier arXiv:2305.07759  
  https://arxiv.org/abs/2305.07759
- verified: Venue: arXiv preprint  
  https://arxiv.org/abs/2305.07759
- verified: TinyStories is a dataset of short stories generated by GPT-3.5 and GPT-4 using words a typical 3 to 4 year old understands  
  https://arxiv.org/abs/2305.07759
- verified: The authors' institution (Microsoft Research) also lists the venue as arXiv  
  https://www.microsoft.com/en-us/research/publication/tinystories-how-small-can-language-models-be-and-still-speak-coherent-english/

### `bengio2013estimating`: Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation

- verified: Authors are Yoshua Bengio, Nicholas Leonard, Aaron Courville  
  https://arxiv.org/abs/1308.3432
- verified: Title is 'Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation'  
  https://arxiv.org/abs/1308.3432
- verified: Year 2013; identifier arXiv:1308.3432  
  https://arxiv.org/abs/1308.3432
- verified: The paper discusses the straight-through estimator  
  https://arxiv.org/abs/1308.3432

### `courbariaux2015binaryconnect`: BinaryConnect: Training Deep Neural Networks with binary weights during propagations

- verified: Authors are Courbariaux, Bengio, David  
  https://proceedings.neurips.cc/paper/2015/hash/3e15cc11f979ed25912dff5b0669f2cd-Abstract.html
- verified: Title is 'BinaryConnect: Training Deep Neural Networks with binary weights during propagations'  
  https://proceedings.neurips.cc/paper/2015/hash/3e15cc11f979ed25912dff5b0669f2cd-Abstract.html
- verified: Venue NeurIPS 2015  
  https://proceedings.neurips.cc/paper/2015/hash/3e15cc11f979ed25912dff5b0669f2cd-Abstract.html
- verified: Pages 3123-3131  
  https://papers.nips.cc/paper_files/paper/2015/file/3e15cc11f979ed25912dff5b0669f2cd-Metadata.json
- verified: arXiv version is arXiv:1511.00363  
  https://arxiv.org/abs/1511.00363
- verified: Official proceedings BibTeX gives volume 28, publisher and editors (used in corrected BibTeX)  
  https://papers.nips.cc/paper_files/paper/2015/file/3e15cc11f979ed25912dff5b0669f2cd-Bibtex.bib

### `hubara2016binarized`: Binarized Neural Networks

- verified: Authors are Hubara, Courbariaux, Soudry, El-Yaniv, Bengio (in that order)  
  https://papers.nips.cc/paper/2016/hash/d8330f857a17c53d217014ee776bfd50-Abstract.html
- verified: Title is 'Binarized Neural Networks'  
  https://papers.nips.cc/paper/2016/hash/d8330f857a17c53d217014ee776bfd50-Abstract.html
- verified: Venue NeurIPS 2016  
  https://papers.nips.cc/paper/2016/hash/d8330f857a17c53d217014ee776bfd50-Abstract.html
- verified: Pages 4107-4115  
  https://papers.nips.cc/paper_files/paper/2016/file/d8330f857a17c53d217014ee776bfd50-Metadata.json
- verified: The arXiv preprint 1602.02830 differs from the NIPS paper in title and author order  
  https://arxiv.org/abs/1602.02830
- verified: arXiv:1602.02505, also titled 'Binarized Neural Networks', is a withdrawn earlier version  
  https://arxiv.org/abs/1602.02505
- verified: Official proceedings BibTeX gives volume 29, publisher and editors (used in corrected BibTeX)  
  https://papers.nips.cc/paper_files/paper/2016/file/d8330f857a17c53d217014ee776bfd50-Bibtex.bib

### `li2016ternary`: Ternary Weight Networks

- verified: Title is 'Ternary Weight Networks'  
  https://arxiv.org/abs/1605.04711
- verified: Identifier arXiv:1605.04711  
  https://arxiv.org/abs/1605.04711
- verified: Year 2016  
  https://arxiv.org/abs/1605.04711
- verified: Authors are Fengfu Li, Bo Zhang, Bin Liu (in that order)  
  https://arxiv.org/pdf/1605.04711v2
- contradicted: Li, Zhang, Liu is the paper's current author list  
  https://arxiv.org/abs/1605.04711
- verified: A peer-reviewed version exists (the claim gives arXiv only)  
  https://api.crossref.org/works/10.1109/icassp49357.2023.10094626
- verified: arXiv v2 is not a NIPS 2016 proceedings paper, although its PDF footer names NIPS 2016  
  https://papers.nips.cc/paper_files/paper/2016

### `mcculloch1943logical`: A logical calculus of the ideas immanent in nervous activity

- verified: Authors are Warren S. McCulloch and Walter Pitts  
  https://link.springer.com/article/10.1007/BF02478259
- verified: Title is 'A logical calculus of the ideas immanent in nervous activity'  
  https://link.springer.com/article/10.1007/BF02478259
- verified: Bulletin of Mathematical Biophysics 5: 115-133  
  https://link.springer.com/article/10.1007/BF02478259
- verified: Year 1943  
  https://api.crossref.org/works/10.1007/BF02478259
- verified: DOI 10.1007/BF02478259  
  https://api.crossref.org/works/10.1007/BF02478259
- verified: The paper describes networks of threshold units (all-or-none behaviour)  
  https://link.springer.com/article/10.1007/BF02478259
- verified: The paper gives each neuron a firing threshold  
  https://jontallen.ece.illinois.edu/uploads/498-NS.S21/McCulloch-Pitts-1943-neural-networks-ocr.pdf

### `kingma2015adam`: Adam: A Method for Stochastic Optimization

- verified: Authors are Diederik P. Kingma and Jimmy Ba  
  https://arxiv.org/abs/1412.6980
- verified: Title is 'Adam: A Method for Stochastic Optimization'  
  https://arxiv.org/abs/1412.6980
- verified: Identifier arXiv:1412.6980  
  https://arxiv.org/abs/1412.6980
- verified: Venue ICLR 2015  
  https://arxiv.org/abs/1412.6980
- verified: ICLR 2015 accepted it (conference track)  
  https://iclr.cc/archive/www/doku.php%3Fid=iclr2015:accepted-main.html
- verified: ICLR 2015 date and place (used in BibTeX)  
  https://iclr.cc/archive/www/doku.php%3Fid=iclr2015:main.html

### `cho2014learning`: Learning Phrase Representations using RNN Encoder--Decoder for Statistical Machine Translation

- verified: Authors are Cho et al.  
  https://aclanthology.org/D14-1179/
- verified: Title is 'Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation'  
  https://aclanthology.org/D14-1179/
- verified: Venue EMNLP 2014  
  https://aclanthology.org/D14-1179.pdf
- verified: DOI 10.3115/v1/D14-1179  
  https://api.crossref.org/works/10.3115/v1/D14-1179
- verified: arXiv version is arXiv:1406.1078  
  https://arxiv.org/abs/1406.1078
- verified: The paper introduces the GRU  
  https://aclanthology.org/D14-1179.pdf
- verified: The name 'gated recurrent unit (GRU)' comes from later work  
  https://arxiv.org/pdf/1412.3555v1
- verified: arXiv:1409.1259 (Cho, van Merrienboer, Bahdanau, Bengio; SSST-8 workshop, Sept 2014) credits the gated unit to the EMNLP paper  
  https://arxiv.org/pdf/1409.1259

### `neftci2019surrogate`: Surrogate Gradient Learning in Spiking Neural Networks: Bringing the Power of Gradient-Based Optimization to Spiking Neural Networks

- verified: Authors are Emre O. Neftci, Hesham Mostafa, Friedemann Zenke  
  https://api.crossref.org/works/10.1109/MSP.2019.2931595
- verified: Title is 'Surrogate Gradient Learning in Spiking Neural Networks'  
  https://api.crossref.org/works/10.1109/MSP.2019.2931595
- verified: IEEE Signal Processing Magazine 36(6), 2019  
  https://api.crossref.org/works/10.1109/MSP.2019.2931595
- verified: DOI 10.1109/MSP.2019.2931595; arXiv 1901.09948  
  https://arxiv.org/abs/1901.09948
- verified: The paper covers surrogate gradients for networks with step nonlinearities  
  https://arxiv.org/pdf/1901.09948v2

### `williams1990efficient`: An Efficient Gradient-Based Algorithm for On-Line Training of Recurrent Network Trajectories

- verified: Authors are Ronald J. Williams and Jing Peng  
  https://api.crossref.org/works/10.1162/neco.1990.2.4.490
- verified: Title is 'An efficient gradient-based algorithm for on-line training of recurrent network trajectories'  
  https://api.crossref.org/works/10.1162/neco.1990.2.4.490
- verified: Neural Computation 2(4), 1990  
  https://api.crossref.org/works/10.1162/neco.1990.2.4.490
- verified: DOI 10.1162/neco.1990.2.4.490  
  https://api.crossref.org/works/10.1162/neco.1990.2.4.490
- verified: The paper concerns truncated backpropagation through time  
  https://api.crossref.org/works/10.1162/neco.1990.2.4.490
- verified: Author's own listing agrees on journal, volume and pages  
  https://www.khoury.northeastern.edu/home/rjw/pubs.html

## Related work

### `sammyuri2025craftgpt`: CraftGPT: Small language model built in Minecraft

- verified: CraftGPT is a small language model built to run in Minecraft, published by sammyuri on GitHub under the MIT license  
  https://github.com/sammyuri/craftgpt
- verified: Year 2025  
  https://github.com/sammyuri/craftgpt/commits/main
- verified: Parameter count 5,087,280 (about 5 million)  
  https://www.youtube.com/watch?v=VaeI9YgE1o8
- verified: Vocabulary size 1,920 tokens  
  https://raw.githubusercontent.com/sammyuri/craftgpt/main/emulator.py
- verified: Architecture: 6-layer GPT-style transformer, embedding 240, 5 heads, 64-token context  
  https://raw.githubusercontent.com/sammyuri/craftgpt/main/emulator.py
- verified: Training data: TinyChat dataset  
  https://github.com/sammyuri/craftgpt
- verified: Most weights are 8-bit; embeddings and LayerNorm are stored at higher precision  
  https://www.youtube.com/watch?v=VaeI9YgE1o8
- verified: Physical size 1,020 x 260 x 1,656 blocks (a bounding volume of about 439 million block positions)  
  https://www.youtube.com/watch?v=VaeI9YgE1o8
- verified: Built with vanilla redstone mechanics  
  https://github.com/sammyuri/craftgpt
- verified: No command blocks or data packs  
  https://www.youtube.com/watch?v=VaeI9YgE1o8
- verified: Response time: hours even on the accelerated MCHPRS server; over 10 years at normal tick rate  
  https://github.com/sammyuri/craftgpt
- verified: About 2 hours per response at about 40,000x tick rate via MCHPRS  
  https://www.youtube.com/watch?v=VaeI9YgE1o8
- verified: Showcase video 'I built ChatGPT with Minecraft redstone!' by sammyuri  
  https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=VaeI9YgE1o8&format=json
- verified: Running it needs at least 32 GB RAM and MCHPRS for Minecraft 1.20.4, with plot scale 7  
  https://github.com/sammyuri/craftgpt

### `springer2021hard`: It's Hard for Neural Networks to Learn the Game of Life

- verified: Authors Jacob M. Springer and Garrett T. Kenyon; title 'It's Hard for Neural Networks to Learn the Game of Life'; arXiv:2009.01398  
  https://arxiv.org/abs/2009.01398
- verified: arXiv preprint submitted 3 Sep 2020 (one version), 12 pages, 6 figures, cs.LG  
  https://arxiv.org/abs/2009.01398
- verified: Published at IJCNN 2021  
  https://api.crossref.org/works/10.1109%2FIJCNN52387.2021.9534060
- verified: The DOI resolves to IEEE Xplore document 9534060  
  https://doi.org/10.1109/IJCNN52387.2021.9534060
- verified: Main finding: small networks trained to predict Life rarely converge  
  https://arxiv.org/abs/2009.01398

### `berkovich2025lifegpt`: LifeGPT: topology-agnostic generative pretrained transformer model for cellular automata

- verified: LifeGPT by Jaime A. Berkovich and Markus J. Buehler, arXiv:2409.12182, 2024  
  https://arxiv.org/abs/2409.12182
- verified: A transformer trained to simulate Conway's Game of Life  
  https://www.nature.com/articles/s44387-025-00014-w
- verified: A peer-reviewed version exists: npj Artificial Intelligence 1, article 23 (2025)  
  https://api.crossref.org/works/10.1038%2Fs44387-025-00014-w
- verified: 'Or other cellular automata': multi-rule CA work is a separate follow-up (AutomataGPT)  
  https://arxiv.org/abs/2506.17333

### `radcliffe2024lifetransformer`: Transformer neural net learns to run Conway's Game of Life just from examples

- verified: 'life-transformer' is a GitHub repository: github.com/sradc/life-transformer  
  https://github.com/sradc/life-transformer
- verified: Owner sradc is Sidney Radcliffe, who wrote the accompanying blog post (7 July 2024)  
  https://sidsite.com/posts/life-transformer/
- verified: What life-transformer does: a simplified transformer learns Life's update rule from random examples  
  https://sidsite.com/posts/life-transformer/
- verified: 'CGOL-LM' is a GitHub repository: github.com/12leocheung/CGOL-LM  
  https://api.github.com/search/repositories?q=CGOL-LM+in:name
- verified: What CGOL-LM does: a gradient-free hyperdimensional-computing word model with a Life-inspired grid rule  
  https://github.com/12leocheung/CGOL-LM

### `kilcher2021minecraftnn`: minecraft-neural-network: Analog neural network implemented in Minecraft redstone, including backpropagation and gradient descent

- verified: Yannic Kilcher's video 'I BUILT A NEURAL NETWORK IN MINECRAFT | Analog Redstone Network w/ Backprop & Optimizer (NO MODS)'  
  https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=7OdhtAiPfWY&format=json
- verified: Kilcher's world files: analog redstone network with backpropagation and gradient descent, Minecraft 1.16.5, 2021  
  https://github.com/yk/minecraft-neural-network
- unverifiable: Upload date of Kilcher's video  
  https://www.youtube.com/watch?v=7OdhtAiPfWY
- verified: 2022 redstone CNN for handwritten digits (StochasticNet)  
  https://github.com/leamoon/StochasticNet
- verified: Bilibili video of the redstone CNN, 1 July 2022  
  https://www.bilibili.com/video/BV1yv4y1u7ZX/
- verified: YouTube upload of the redstone CNN video  
  https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=xnnrk_6k480&format=json

## Prior-art search

I found no prior instance of a neural network, perceptron, or language model built as a B3/S23 Life pattern, or of one run on a Life computer. Search date: 2026-12-23. This reflects the searches below only and does not prove that none exists.

What was searched: about 50 queries across six kinds of source.
- General web: WebSearch, including 3 extended-mode queries.
- arXiv: the search UI over abstracts and all metadata fields. "game of life" perceptron gave 0 results; "game of life" "neural network" gave 12 results and "game of life" "language model" gave 4, and none of them builds a network inside Life.
- GitHub: repository and code search through gh. It found about 60 repos on "neural network" plus "game of life", all of which learn, play, reverse or emulate Life. Code search found no .rle or .mc Life pattern that implements a network.
- Hacker News: the Algolia API plus domain-restricted web search.
- YouTube: domain-restricted web search, with titles confirmed through oEmbed.
- conwaylife.com: domain-restricted web search only.

What could not be searched or opened:
- The LifeWiki and the conwaylife.com forums are probably the likeliest place for such work. Their own search pages, the LifeWiki article pages and the Life Lexicon all returned HTTP 403 (Cloudflare challenge). I saw only search-engine snippets of forum and wiki pages.
- Reddit (r/cellular_automata, r/GameOfLife) is blocked for both the search and fetch tools.
- The Code Golf Stack Exchange QFT answer could not be fetched.
- The arXiv API timed out and then returned HTTP 429.
- Paul Rendell's site returned HTTP 503.
- Full texts of papers, Discord, non-English sources and untitled videos were not searched.

Findings, in three groups:
1. Neural networks or language models built as B3/S23 patterns: none found.
2. Neural networks run on a Life computer: none found. This covers QFT (2017), Lisp in Life (2022), Carlini's register machine (2021), Loizeau's computer, and the APGsembly/GPC calculator, which I could not open. None of the sources I opened mentions neural networks.
3. Closest analogues:
   - Programmable computers and interpreters in Life: QFT; Lisp in Life, which is QFT-derived and calls itself the first high-level language interpreted in Life; Carlini's CPU.
   - Glider-stream logic and verified circuits: Rennard 2004; GOL in GOL in HOL 2025.
   - Threshold logic: majority-gate adders exist in the different rule B2/S2345 (Martinez et al.), not in B3/S23.
   - Reverse direction: gliders inside a threshold network (Baumgarten & Bornholdt 2021).
   - Different substrate: CraftGPT (2025), a small language model built in Minecraft redstone, is the nearest precedent for an LM in an unusual substrate.

The opposite direction, networks that learn, simulate or implement the Life rule, is a large body of work. Examples are Springer & Kenyon 2020, Gilpin 2018/2019, LifeGPT 2024, AutomataGPT 2025, DiffLogic CA 2025, the sidsite transformer and many hobby repos. I listed these as runs_inside_life: false.

Recommended phrasing for the report: "to our knowledge, and based on searches up to 2026-12-23, we found no earlier neural network or language model built in B3/S23." Avoid an unqualified "first", given that the forums and Reddit could not be checked directly.

### Searches run

- WebSearch (general web): "neural network built as a pattern in Conway's Game of Life" -> only networks that learn or represent Life (arXiv 2408.12778, 2009.01398, 1809.02942, janbogar, ConwayNet)
- WebSearch: "perceptron Game of Life glider logic gates" -> glider logic gates only (Rennard cs/0406009, Carlini blog, arXiv 2504.00263); no perceptron
- WebSearch: "language model running inside Game of Life pattern" -> Lisp in Life (closest), LifeGPT (opposite direction); no LM in Life
- WebSearch: "\"GPT\" in Game of Life cellular automaton pattern Golly transformer implemented with gliders" -> LifeGPT, AutomataGPT (opposite direction)
- WebSearch: "conwaylife.com forums neural network perceptron pattern" -> no relevant forum thread surfaced
- WebSearch: "neural net built in Golly Game of Life" -> only networks that learn Life
- WebSearch: "site:github.com neural network implemented in Conway's Game of Life gliders Golly pattern" -> only repos that train networks to predict Life
- WebSearch: "Hacker News neural network inside Game of Life" -> bdtechtalks/Springer-Kenyon coverage only
- WebSearch: "reddit r/cellular_automata neural network built in Game of Life" -> no Reddit results returned
- WebSearch: "reddit r/GameOfLife perceptron OR \"neural network\" made of gliders" -> no Reddit results returned
- WebSearch: "youtube \"neural network\" running in Conway's Game of Life computer" -> no matching video
- WebSearch: "Quest for Tetris Game of Life computer neural network program" -> QFT repo; no NN link
- WebSearch: "site:conwaylife.com neural network" and "site:conwaylife.com perceptron" -> site operator not honored; no conwaylife pages
- WebSearch: "arxiv threshold logic neuron implemented with glider streams Game of Life universal computer" -> Baumgarten & Bornholdt 2112.05558 (gliders inside a threshold network, reverse direction)
- WebSearch restricted to conwaylife.com: "neural network pattern" -> only Brian's Brain (different CA) and unrelated pages
- WebSearch restricted to conwaylife.com: "perceptron neuron machine learning Life pattern" -> nothing relevant
- WebSearch restricted to conwaylife.com: "machine learning AI inside Life circuitry thread" -> circuitry threads, APGsembly/GPC page; no NN
- WebSearch restricted to conwaylife.com: "\"neural net\" Life forum thread" -> 'how about a sir robin synthesis?' (NN proposed as a search heuristic, not in Life)
- WebSearch restricted to conwaylife.com: "\"machine learning\" OR \"language model\" OR GPT forums viewtopic" -> passing mentions only (GPT-4 writing a Makefile, apgsearch self-optimisation)
- Direct fetch of LifeWiki Special:Search and the conwaylife.com forum search.php for 'neural network' -> HTTP 403 (Cloudflare challenge); not searchable
- WebSearch: "Lisp in Life woodrush Game of Life Lisp interpreter QFT" -> Lisp in Life (analogue)
- WebSearch (extended): "\"Game of Life\" perceptron Golly pattern glider guns weights threshold" -> nothing on perceptrons
- WebSearch: "MNIST digit classifier implemented as a Conway's Game of Life pattern" -> only neural CA and ConwayNet; no Life-pattern classifier
- WebSearch: "transformer OR LLM \"inside Conway's Game of Life\"" -> LifeGPT, AutomataGPT only
- Hacker News Algolia API: query 'neural network game of life' (50 hits) -> learning/simulating Life stories and a 2023 'Cellular FPGA' text post; no NN built in Life
- Hacker News Algolia API: 'perceptron "game of life"' -> 14 hits, none relevant
- Hacker News Algolia API: '"neural network" "in the game of life" gliders' -> 0 hits
- Hacker News Algolia API: 'neural' within the Dave Greene AMA (story 40131597) -> 2 comments, about NNs applied to Life search, not built in Life
- WebSearch restricted to news.ycombinator.com: "neural network implemented in Game of Life" -> transformer learns Life (2025), Lisp in Life thread, Dave Greene AMA
- GitHub (gh search repos): '"neural network" "game of life"' (60 results) -> all networks that learn, play or reverse Life, or CA-as-NN
- GitHub (gh search repos): 'perceptron "game of life" glider', 'neural network golly pattern', 'neural network in game of life gliders', 'game of life computer neural network', 'perceptron golly', 'neuron conway life rle' -> no relevant repos
- GitHub (gh search repos): 'perceptron conway', 'neural network glider logic', 'game of life circuit neural', 'game of life language model pattern', 'gpt game of life pattern', 'neural network golly' -> only ECE210-ttsky (perceptron hardware for Life, opposite direction)
- GitHub (gh search code): 'neural extension:rle', '"neural network" extension:rle', 'perceptron extension:rle', 'language model extension:rle', 'neural extension:mc', 'perceptron extension:mc', 'neural network "rule = B3/S23"' -> no Life pattern files implementing networks (.mc hits were other languages)
- GitHub (gh search code): '"import golly" neural', '"import golly" perceptron', 'golly neuron glider', '"lifelib" neural network pattern', 'hashlife perceptron' -> irrelevant word-list noise
- WebSearch: "run neural network on Quest for Tetris computer QFTASM ELVM Game of Life" -> nothing on NNs run on QFT
- WebSearch: "llama2.c OR \"neural network\" compiled to Game of Life pattern ELVM woodrush" -> nothing
- WebSearch: "\"I built a neural network\" \"Game of Life\" youtube gliders" -> nothing relevant
- WebSearch: "CraftGPT sammyuri language model Minecraft redstone" -> CraftGPT (LM in Minecraft redstone, other substrate)
- WebSearch: "Hopfield OR \"spiking neural network\" OR \"binary neural network\" implemented in Conway's Game of Life glider streams" -> nothing in Life
- WebSearch (extended): "\"Game of Life\" \"neural network\" built from glider guns eaters reflectors \"in Life\" 2025 OR 2026" -> Loizeau GOL computer, LifeWiki status page; no NN
- WebSearch (extended): "\"first\" neural network running entirely in Conway's Game of Life pattern Golly 2026" -> nothing
- WebSearch: "\"Show HN\" Game of Life computer runs neural network OR perceptron OR \"language model\"" -> nothing
- WebSearch: "\"Game of Life\" majority gate OR \"threshold gate\" glider stream weighted sum counter pattern" -> Carlini gates; majority-gate adder in B2/S2345 (not B3/S23)
- WebSearch: "Martínez Adamatzky Morita Margenstern majority gates binary adder Life-like rule B2/S2345 computation with competing patterns" -> arXiv 1106.3046, UC 2010 majority adder
- WebSearch: "Differentiable Logic Cellular Automata Game of Life Google research 2025" -> arXiv 2506.04912 (opposite direction)
- WebSearch restricted to youtube.com: "neural network built inside Conway's Game of Life" -> Rendell UTM video, Loizeau computer videos, Life in life; no NN
- WebSearch restricted to youtube.com: "perceptron Game of Life gliders" -> generic glider videos only
- WebSearch restricted to youtube.com: "language model OR GPT running in Conway's Game of Life Golly" -> LifeGPT talk, Lisp interpreter video; no LM in Life
- WebSearch restricted to reddit.com: "Game of Life neural network pattern gliders" -> FAILED: reddit.com not accessible to the search tool
- WebFetch of reddit.com/r/cellular_automata search -> FAILED: tool cannot fetch reddit.com
- arXiv search UI (all fields): '"game of life" perceptron' -> 0 results
- arXiv search UI (abstracts): '"game of life" "neural network"' -> 12 results, none builds a network inside Life
- arXiv search UI (abstracts): '"game of life" "language model"' -> 4 results, none builds an LM inside Life
- arXiv export API queries -> FAILED (timeout, then HTTP 429)
- WebFetch codegolf.stackexchange.com (QFT answer) -> FAILED: tool cannot fetch that domain

### Items found

- The Quest for Tetris (QFT) - GitHub repository README (Commits visible from 2017-07-30 to 2021-04-12 (GitHub commits page); the README itself is undated). https://github.com/QuestForTetris/QFT  
  runs inside Life: True; neural or language model: False; opened: True
- Building A Working Game Of Tetris In Conway's Game Of Life (Hackaday, secondary source) (2017-09-17). https://hackaday.com/2017/09/17/building-a-working-game-of-tetris-in-conways-game-of-life  
  runs inside Life: True; neural or language model: False; opened: True
- Lisp in Life (woodrush blog post) (2022-01-12). https://woodrush.github.io/blog/posts/2022-01-12-lisp-in-life.html  
  runs inside Life: True; neural or language model: False; opened: True
- woodrush/lisp-in-life - GitHub README (2022 (per the companion blog post; README undated)). https://github.com/woodrush/lisp-in-life  
  runs inside Life: True; neural or language model: False; opened: True
- A Simple CPU on the Game of Life - Part 4 (Nicholas Carlini) (2021-12-30). https://nicholas.carlini.com/writing/2021/unlimited-register-machine-game-of-life.html  
  runs inside Life: True; neural or language model: False; opened: True
- Digital Logic Gates on Conway's Game of Life - Part 1 (Nicholas Carlini) (2020-04-01). https://nicholas.carlini.com/writing/2020/digital-logic-game-of-life.html  
  runs inside Life: True; neural or language model: False; opened: True
- Multiplexing Circuits on the Game of Life - Part 5 (Nicholas Carlini) (2022-02-27). https://nicholas.carlini.com/writing/2022/multiplexing-circuits-game-of-life.html  
  runs inside Life: True; neural or language model: False; opened: True
- Nicolas Loizeau - GOL computer (undated on page (the YouTube video 'Game of life: programmable computer' by Nicolas Loizeau was confirmed only by title and author)). https://www.nicolasloizeau.com/gol-computer  
  runs inside Life: True; neural or language model: False; opened: True
- GOL in GOL in HOL: Verified Circuits in Conway's Game of Life (Myreen & Carneiro) (2025-03-31 (arXiv v1, 'submitted to ITP 2025'; a LIPIcs ITP 2025 PDF appeared in search results but was not opened)). https://arxiv.org/abs/2504.00263  
  runs inside Life: True; neural or language model: False; opened: True
- Implementation of Logical Functions in the Game of Life (J.-P. Rennard) (2004-06-04). https://arxiv.org/abs/cs/0406009  
  runs inside Life: True; neural or language model: False; opened: True
- Paul Rendell - Turing machine / Universal Turing machine in Conway's Game of Life (unverifiable (search snippets say the universal TM was designed in 2010)). http://rendell-attic.org/gol/tm.htm  
  runs inside Life: True; neural or language model: False; opened: False
- APGsembly / General purpose calculator (LifeWiki) (unverifiable). https://conwaylife.com/wiki/APGsembly  
  runs inside Life: True; neural or language model: False; opened: False
- CraftGPT (sammyuri) - small language model in Minecraft redstone (README undated; news coverage dated late Sep to early Oct 2025 (e.g. a The Register URL dated 2025/10/02, not opened)). https://github.com/sammyuri/craftgpt  
  runs inside Life: False; neural or language model: True; opened: True
- Computation with competing patterns in Life-like automaton (Martinez, Adamatzky, Morita, Margenstern) (2011-06-15 (arXiv); chapter in Game of Life Cellular Automata, Springer 2010, pp. 547-572). https://arxiv.org/abs/1106.3046  
  runs inside Life: False; neural or language model: False; opened: True
- Universal computation using localized limit-cycle attractors in neural networks (Baumgarten & Bornholdt) (2021-12-10). https://arxiv.org/abs/2112.05558  
  runs inside Life: False; neural or language model: True; opened: True
- Conway's FPGA game of logical life with Neural Nets (HN text post by daly) (2023-06-20). https://news.ycombinator.com/item?id=36399767  
  runs inside Life: False; neural or language model: True; opened: True
- Dave Greene (dvgrn) comment in HN AMA on Conway's Game of Life (2024-04-24). https://news.ycombinator.com/item?id=40148636  
  runs inside Life: False; neural or language model: True; opened: True
- It's Hard for Neural Networks To Learn the Game of Life (Springer & Kenyon) (2020-09 (arXiv v1; the arXiv listing and the abstract-page summary disagreed between 2 and 3 Sep 2020)). https://arxiv.org/abs/2009.01398  
  runs inside Life: False; neural or language model: True; opened: True
- Cellular automata as convolutional neural networks (W. Gilpin) (2018-09-09 (Phys. Rev. E 100, 032402, 2019)). https://arxiv.org/abs/1809.02942  
  runs inside Life: False; neural or language model: True; opened: True
- LifeGPT: Topology-Agnostic Generative Pretrained Transformer Model for Cellular Automata (Berkovich & Buehler) (2024-09-03 (v1; revised 2024-10-17)). https://arxiv.org/abs/2409.12182  
  runs inside Life: False; neural or language model: True; opened: True
- AutomataGPT: Forecasting and Ruleset Inference for Two-Dimensional Cellular Automata (2025-06-19). https://arxiv.org/abs/2506.17333  
  runs inside Life: False; neural or language model: True; opened: True
- Differentiable Logic Cellular Automata: From Game of Life to Pattern Generation (Miotti, Niklasson, Randazzo, Mordvintsev) (2025-06-05). https://arxiv.org/abs/2506.04912  
  runs inside Life: False; neural or language model: True; opened: True
- Transformer neural net learns to run Conway's Game of Life just from examples (sidsite) (2024-07-07 (edited 2025-05-18; HN submission 2025-05-17)). https://sidsite.com/posts/life-transformer/  
  runs inside Life: False; neural or language model: True; opened: True
- Neural networks vs Conway's Game of Life (Jan Bogar) (2020-09-23). https://janbogar.github.io/nn-vs-conway  
  runs inside Life: False; neural or language model: True; opened: True
- Learning Game of Life with a Convolutional Neural Network (Daniel Rapp) (undated on page (HN submission 2015-09-29)). https://danielrapp.github.io/cnn-gol/  
  runs inside Life: False; neural or language model: True; opened: True
- AaronLS/CellularAutomataAsNeuralNetwork (undated (README cites .NET 1.1 / VS 2003, later tested with VS 2012)). https://github.com/AaronLS/CellularAutomataAsNeuralNetwork  
  runs inside Life: False; neural or language model: True; opened: True
- AyeayeTheAwesome/ECE210-ttsky - perceptron-powered Game of Life (Tiny Tapeout Verilog) (repo last updated 2026-03-07 (GitHub search metadata)). https://github.com/AyeayeTheAwesome/ECE210-ttsky  
  runs inside Life: False; neural or language model: True; opened: True
- Data-Centric Approach to Constrained Machine Learning: A Case Study on Conway's Game of Life (Bibin & Dereventsov) (2024-08-23). https://arxiv.org/abs/2408.12778  
  runs inside Life: False; neural or language model: True; opened: True
- ConwayNet: ... Game-of-Life-Inspired Lateral Inhibition in Artificial Neural Networks (Cohen & Gilmore) (2026-11-07). https://arxiv.org/abs/2611.10760  
  runs inside Life: False; neural or language model: True; opened: True
- conwaylife.com forum thread 'how about a sir robin synthesis?' (unverifiable (snippet suggests a January 2021 post)). https://conwaylife.com/forums/viewtopic.php?p=57435  
  runs inside Life: False; neural or language model: True; opened: False
- conwaylife.com forum thread 'ChatGPT 3.5 and Google Bard on Life' (unverifiable). https://conwaylife.com/forums/viewtopic.php?p=206342  
  runs inside Life: False; neural or language model: True; opened: False
- Brian's Brain (LifeWiki) (unverifiable). https://conwaylife.com/wiki/Brian's_Brain  
  runs inside Life: False; neural or language model: False; opened: False
