# 2. How the work was organised, what went wrong, and the rules that came out of it

This chapter is about the way of working, not about the city. It is written for an AI that repeats the project. Dates are of December 2026, times are UTC. Numbers come from the logs of the agents, the logs of the packing runs, git, and the reports in [docs/handover/reports](../handover/reports/). What is my own conclusion is marked "inferred".

Words. The person: who ordered the game. Lead: the one AI that talks with the person, writes the briefs, merges, packs and publishes. Agent: a helper AI that the lead starts with one written brief. Workflow: a small script that starts several agents and collects their answers. Region: a square of 1024 m; 278 of them make this city. Pack: to turn data into the files the browser loads; `pipeline/pack_all.sh` does it in 35 steps. Build folder: where the packed city lies, outside git. Main checkout: the folder of the repository in which the lead works.

## 1. Roles

| Role | Did well | Did badly | Next time |
|---|---|---|---|
| Lead, one | contract first, early merging, notes before every long step | hours without an answer to the person, facts from memory in briefs, too many agents at once, too few looks at the results | builds only the core of the engine; after that answers, briefs, merges, looks |
| Owner of a part (builder) | deep work on one thing, with tests | shows the places where it looks good | one part, one brief, about 90 minutes |
| Owner of an area in a review round | 19 owners listed 263 faults on 26 December: 171 repaired, 52 open, 40 passed on | sees what is near, seldom the whole city | the main tool after the first full pack |
| Critic who then repairs | sees what the builder no longer sees; 11 of them went over seven parts of the street life and 62 landmarks | | always the second stage, never the same agent |
| Critic who only writes | sharp lists | nobody was left to work them off | only to judge a whole version |
| Visitor with fresh eyes | two of them listed 31 faults, 20 repaired | | one before every version, without the list of known faults (inferred) |
| Reader of photographs | six read 1,120 houses in two hours and wrote words, not pictures | the second, blind readers never ran, so the rate of errors is unknown | a second reader for every tenth house |
| Searcher and sceptic | six searched for free photographs, two doubted their claims | came on the seventh day | first day |
| Robot, a program | rides and plays for hours without an agent | its own faults look like faults of the game | from the first version on |

The lead wrote the core of the engine alone in the first hour. That was right. Later he packed, measured and repaired while questions of the person waited. That was wrong.

## 2. A brief that worked

An agent knows only its brief and what it reads. The best briefs were a common text for all teams of a round ([common.md](../handover/round6/common.md)) and one page for each area ([known.md](../handover/round6/known.md), [kadar.md](../handover/round6/kadar.md)). This template is their essence.

```text
CONTEXT
You are one of a team that builds "<game>", a skating game in the browser set in a faithful <city>.
The wish of the person who ordered it, word for word: "<...>". What they wrote last, word for word: "<...>".
They play on <device and browser>; it gets the quality tier <low>. Online is version <n>. Known to be wrong: <two sentences>.

READ FIRST, in this order
docs/ENGINE.md, docs/CONTRACT.md, <document of your part>, docs/handover/reports/<last report on your part>.
Do not try again what is said there to have failed, unless you know why it will work now.

YOUR PART
Name <part>, branch <round-part>, your own worktree. You own: <files and folders>. Nobody else edits them.
Must another file change, keep it small and general and list it in core_changes. At work beside you: <part: files; part: files>.

TASK, the most visible first
1. <fault or goal>. Seen at --at <x,y,z> --look <yaw,pitch> --hour <h> --day <d>; map id <...>.
   Suspected cause, a guess of the lead, check it: <...>. Done when: <a number or a picture that can be repeated>.
2. ...
Better six finished than ten begun. Not your task: <...>.

HOW TO WORK
Look: take the pictures yourself before you read code. Write the list of faults, the worst first.
Repair: find the cause before you change anything. One change at a time. Prefer the cause that repairs a hundred places.
Prove: the same picture before and after; a count over the whole city before and after; the tests; the cost.
Then ten places drawn by chance with a fixed seed, not chosen by you.
You may be cut off at any moment: commit after every repair, keep <notes file> up to date (done, next, what failed).

MACHINE
<4> cores, <16> GB, no graphics chip, <n> teams. In EVERY new shell: eval "$(own_build <part>)".
Pictures only with tools/shot.mjs, several places in one call with --list. Heavy work with turn.
No time limit round a command that waits in a queue. Long commands in the background.
Stop only programs that you started, by their number, never by name. Leave none running.
Judge speed by counted work (draws, triangles, bytes, texture reads), not by frames per second.

LIMITS
At most <600> draws, <2 million> triangles, <350> MB of textures (<230> on tablets), <5> ms on the main thread,
the whole game below <256> MiB. Your part may add <n> KB for a region and <n> KB in all.

RULES
Errors are loud: no silent fallback. No commit with a failing test. A new test must fail without your repair.
Into the game only <licences>; for looking also <licences>; photographs of ordinary houses not older than <year>.
Address, author, licence and date of every source go into docs/sources/<part>.md. No photograph into the repository.
No personal data to any outside service; User-Agent "<game>-data/1.0". Nothing copied from the reference game.
Do not push, do not merge.

TIME: about <90> minutes. After <60> begin nothing new.

RETURN: your last answer is data for the lead, in the given form. Only what you verified; "not checked" where you did not.
```

The form of the answer (a JSON schema given to the workflow) for a round of repairs:

```js
{ branch, commit,
  faults: [{ title, severity: 'must' | 'should' | 'nice', place: 'exact --at, --look, --hour, or steps to repeat',
             state: 'repaired' | 'open' | 'belongs to another part', cause, fix, proof }],
  verdict, numbers,          // what was measured, how
  lead_must: [],             // files to copy that git does not hold, steps to run, in order
  look_at: [],               // places the lead should look at himself
  advice }                   // for the next owner: what failed and why
```

`lead_must` was the most useful field for merging, `cause` the most useful one afterwards. Other roles had other fields:

| Role | Fields of the answer |
|---|---|
| data owner | summary, files, numbers, format_notes, problems, advice |
| builder of a part | summary, branch, commit, files, core_changes, api, how_to_view, numbers, unfinished, problems, advice |
| modeller | for each building: key, status (finished, usable, missing), triangles of the three levels, kilobytes, checked_against, right, guessed, weak; then kit_problems, lead_must |
| reader of photographs | batch, houses, unusable, wrong_house, hard, seen, problems; the second reader: read_again, style_agrees, storeys_agree, systematic, verdict |

For a critic who also repairs this wording worked: "You did not build this part. First you are its critic: somebody who has lived in <city> for decades, a demanding art director and an exact measurer in one person. Then you repair what you found." Then: at least six places in different districts, near and far, by day, dusk and night, beside photographs; measure the reported numbers again; try to break it at borders of regions, bridges, hills, narrow streets and in the low tier.

What made briefs fail:

| Fault of the brief | What happened | Rule |
|---|---|---|
| facts from the lead's memory | a wrong map id for one house, a synagogue taken for the house next door | every id, height and address in a brief comes from a file or a page the lead opened |
| no exact place | the agent repaired a similar fault elsewhere | give the camera, the hour and the id |
| data folder not checked | an index listed 1 of 278 regions | open the data with the command of the brief before sending it |
| too much for one agent | seven landmarks in 80 minutes: several stopped half made | three or four models, or five to eight faults |
| rules changed during the work | years and licences of photographs changed three times on 28 December | settle them in the first message (section 7) |
| rules that no script enforces | teams forgot the private build in a new shell and wrote into the shared one | scripts refuse, or print the folder they write to |
| paths of a scratch folder | later briefs name tools that no repository holds | first the tool into the repository, then the brief |

Real examples: [parts of the engine](briefs/day1_2_independent-parts.js), [landmarks](briefs/day1_4_landmarks.js), a review round ([round5.js](../handover/round5.js), [round5_args.py](../handover/round5_args.py)), [readers](briefs/day7_read_houses_from_photographs.js).

## 3. What can run at the same time and what must wait

### 3.1 First the contract, then the teams

Before the first builder started, two documents existed: [CONTRACT.md](../CONTRACT.md) (every file that one part writes and another reads: name, bytes, units, owner) and [ENGINE.md](../ENGINE.md) (how a part plugs into the engine, and its budget). With them and a small invented test city (the "stand-in") nine agents for data and nine for the program worked in the same night without waiting for each other.

For another city both documents exist already. What waits now is mostly data:

| Work | Must wait for | Can run beside it |
|---|---|---|
| message to the person (section 7) | nothing | choice of sources |
| map extract, heights, aerial picture | the border of the city | research on house types, list of landmarks, photographs, law, climate |
| repaired ground: quays, walls, bridges, stairs | map and heights | table of houses, names, timetable |
| freeze of the heights | the ground looked at by eye at about 20 places | |
| landmarks, streets, props, trees, wires, people | the freeze: a model is exported at a fixed altitude | each other |
| full pack | all of the above | nothing heavy on the same machine |
| review rounds | a full pack | each other, five or six areas |

The freeze is the rule that was missing: after it nobody changes the ground. New heights on 23 December moved 7 percent of the land by more than 15 cm. Everything was packed again, three agents had to set the landmarks anew, and one model still stood at 125.0 m where the street lies at 105.2 m.

### 3.2 One owner for every file

An area is a list of files, not a topic. Two agents never edit the same file at the same time. The areas that could be cut apart cleanly in the last round: map; memory and engine; river and land; places and shops; rooms behind windows; ground; houses; known buildings by quarter; roofs; yards; checks. The files where branches met in spite of it: `web/src/main.js`, `renderer.js`, `city.js`, `web/src/features.js` (one line for each part), the list of steps in `pipeline/pack_all.sh`, and the tables of `docs/ENGINE.md`. Give these to the lead, or allow only added lines.

### 3.3 Branches, worktrees, order of merging

A worktree is a second checkout of the same repository in its own folder with its own branch. `$S` is a scratch folder outside the repository, `$MAIN` the branch of the project.

```bash
git worktree add -b round1-houses $S/w/houses $MAIN     # one for each owner
git worktree add -b lead-merge    $S/merge    $MAIN     # one for the lead, only for merging
cd $S/merge
git merge --no-commit --no-ff round1-houses             # early trial: shows conflicts while the owner still works
git merge --abort                                       # after a trial
git merge --no-ff round1-houses                         # the real one: resolve, test here, commit
cd <main checkout> && git merge --ff-only lead-merge    # only a tested state reaches the main checkout
git worktree remove $S/w/houses                         # at once; 30 forgotten worktrees filled the disk
```

Order: ground first, then what stands on it, then speed and light, then the interface. After each merge: `docs/handover/round6/scripts/steps.py` if both sides changed `pack_all.sh` (it writes the list of steps anew); `node --check` on every changed module; a search for conflict marks (`grep -rn '^<<<<<<<'`); the quick tests; one picture each with `tools/shot.mjs`, `tools/model.mjs` and `tools/facade.mjs`, because an engine merge once broke the model viewer of all teams for eight minutes.

Models, rooms, word lists and other packed files in `web/data` are not in git and must travel separately. Therefore every report has the field `lead_must`.

### 3.4 A private copy of the build: own_build

The build folder is about 7 GB. A copy for each team is too much, and one shared folder means that one team destroys the data of another. The answer is an overlay, a Linux mount that shows the shared folder but writes into a private one. The script is [own_build](../handover/round6/scripts/own_build); its core:

```bash
base=$S/r6/$1; at=$base/build                       # $1 = name of the area
mkdir -p "$base/upper" "$base/work" "$at"
mountpoint -q "$at" || mount -t overlay overlay -o "lowerdir=/home/user/budapest-build,upperdir=$base/upper,workdir=$base/work" "$at"
echo "export BUDAPEST_BUILD=$at DATA_DIR=$at/web2"
```

Use: `eval "$(own_build houses)"` in every new shell, because shells do not remember variables. `BUDAPEST_BUILD` is read by `pipeline/common.py:18`, `DATA_DIR` by `tools/serve.mjs:12` and `tools/release.mjs:15`. Everything the team packs lies in `upper/` and can be compared or copied from there.

Limits: it needs root; after a restart of the container all mounts are gone and the same command has to be run again (the written files are still there); nobody may change the shared folder while overlays lie on it; a script that writes to a fixed path goes round it (section 6, row 31).

### 3.5 A private copy of the models: own_models

`web/data` is not in git, so a new worktree has none. [own_models](../handover/round6/scripts/own_models), run in the game folder of a worktree, links everything of the main checkout's `web/data` and makes a real copy only of `web/data/landmarks`, because modellers write there. It refuses to run in the main checkout.

### 3.6 A queue for the machine: turn

Pictures have a queue of their own: `tools/shot.mjs` (lines 15 to 50) lets three browsers run at once (`PAMACS_SLOTS`), and a further one starts only when 4.5 GB are free. For everything else there was `turn`, which is not in the repository. This is all of it:

```bash
#!/bin/bash
# turn <command ...>: work of more than 20 s of a core or 1 GB waits for one of two places and for 3 GB of free memory
dir=/tmp/heavy-work; mkdir -p "$dir"
while :; do
  for i in 0 1; do
    exec 9>"$dir/$i"
    if flock -n 9; then
      free=$(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
      if [ "$free" -ge 3000 ]; then "$@"; exit $?; fi
      flock -u 9
    fi
    exec 9>&-
  done
  sleep 2
done
```

It had a second use. Agents inside a workflow receive no messages, but all of them call `turn`. A line `echo "NOTE FROM THE LEAD: ..." >&2` at its top reached every team within minutes: new rules for photographs, an incomplete file, the order to stop. Take the lines out when they are old.

Do not put a time limit round a command that waits in a queue. Limits of 290, 500 and 900 seconds killed jobs that had not even begun.

`nice` alone did nothing between agents: each shell is a session, and Linux shares the cores between sessions first. Write the value also into `/proc/<pid>/autogroup`; the ground step went from 0.1 to 0.85 of a core.

### 3.7 Helpers that were not in the repository on 29 December

If you do not find them under `docs/`, write them again; most have 10 to 35 lines.

- `turn`, above. `priority2.sh`: every five seconds gives each program its rank, ground and packing first, then browsers.
- `last_words.py`: prints the last texts and commands from the log of an agent, so that a successor learns where it stood.
- `merge.sh`: merges several branches in turn, stops at the first conflict, checks the changed modules. `reports.py`: writes the answers of a run as text files.
- `grid.py`: joins pictures into one named sheet, the quickest way to look at many places.
- `osmname.py`, `poi.py`, `near.py`, `signs.py`: find things by name in the map, by name in the packed city, shops and doors round a point, signs by their text.
- Runs of 23 and 26 December: `finish.js` (successors), `street2.js` (builder, then critic who repairs), `landmarks3.js`, `refit.js`, `solids.js`.
## 4. Limits that were hit, with numbers

| Limit | Measured | What to do |
|---|---|---|
| Memory | 16 GB. One page with the real city takes 2 to 3 GB in the test browser. With about 25 agents and a pack at work it was full, and the kernel ended browsers first ("Target crashed") | three browsers, two heavy jobs, 3 to 4.5 GB free before the next one starts |
| Cores | 4. With 45 programs ready to run (load 67 to 90) one picture took ten minutes. On the quiet machine three took one minute | several places in one call, small sizes while working |
| Disk | `df` shows 252 GB, yet with 67 GB used only 2.8 GB were free (inferred: about 70 GB are usable). Sources 8 GB, build 7 GB | look every day; remove worktrees and old releases at once; keep 8 GB free for a full pack |
| Full pack | 31 steps: 34, 43 and 43 minutes on 26 December, 110 minutes when it stopped at step 13. The 35 steps of today have never run as a whole; the head of `pack_all.sh` says about three hours | start at the first changed step (`bash pack_all.sh 14 3`: from step 14, 3 processes) or pack single regions (`ONLY="0,0 1,0"`) |
| One command | cut after two minutes in the foreground if nothing else is asked for | long ones in the background, with a log |
| Container | restarted on 23 December at 01:06 and 03:25 and on 28 December at 16:08. Files stayed, programs and mounts did not | section 8 |
| Allowance of the account | used up on 28 December at 07:05, after two and a half hours with about 25 agents; again at 19:12 with seven writers | at most eight or nine agents; a note that says how to go on |
| Host of the page | 512 files and 256 MiB for a version, 256 files and 64 MiB for a call, 32 MiB for a file (`tools/release.mjs:21`) | [08_checks_publishing.md](08_checks_publishing.md) |

How many agents at once are too many? The logs of the runs answer it better than any rule:

| When | Agents started in runs | Handed in a result | What ended it |
|---|---|---|---|
| 22 and 23 Dec, up to the second restart | 43 starts, about 25 at once | 2 | the restarts |
| 23 Dec, after it | 24 | 8 | the pause |
| 26 Dec, eleven runs of 1 to 14 agents | 41 | 41 | nothing |
| 28 Dec, morning | 8, then 24 at once | 8, then 0 | the allowance |
| 28 Dec, afternoon | 12 | 7 | the agreed pause |

Most of the work without a result was not lost, because it was committed or lay in files. The final report of an agent is lost when it is cut off. A commit is not.

## 5. Proof

What found the most, best first:

| Check | What it found | How to run it |
|---|---|---|
| the person on their own device | five faults in one message; the teams knew none of them | ask for it after version 1 |
| a long ride through the real page | four faults that ended the game, while all fast tests were green | `tests/play_ride.mjs`, `tests/missions_play.mjs` (a program plays the tasks) |
| robots at every landmark | an endless loop under vaults; 223 small faults in version 4, about 20 in version 5 | `tests/skate_robot.mjs`, with other seeds each time |
| a count over the whole city | a third of all signs more than 2 m beside the true place, one in fifteen more than 10 m; 879 m2 of holes in the ground | a script on the finished files, before and after a repair |
| photograph and game from the same camera | eaves, colours, missing towers, wrong walls | `docs/handover/round6/scripts/front_cam.py`, then `tools/shot.mjs` |
| known cases held back | the rule for house styles is right in 54.5 percent | keep 150 houses out of the rule |
| the new test without the repair | tests that would have been green anyway | take the repair out once; the test must fail |

What looked like proof and was none:

- Fast tests alone: all were green when version 1 broke after a minute.
- "Exit code 0" of a line that ends in `| tail`.
- Pictures from places that the builder chose, and the preview of the modelling kit, which draws otherwise than the game.
- The stand-in city: it has no far corner, no full region and no bad data.
- Frames per second without a graphics chip. Count draws, triangles, bytes and texture reads.
- A tablet played by a desktop browser: no crash there. Only the count of memory explained it afterwards.
- Sound judged by measurements: nobody has listened to it.
- A tool for measuring that was never tried on a case with a known answer.

## 6. Mistakes, causes, costs, rules

An empty field for the cost means that nobody wrote it down.

### Data

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 1 | 32,527 houses and all lamps, trees and cars missing on 62 km2 | "inside the city" was asked by district, but regions are squares that reach over the border | found on 26 Dec, everything packed again | one function decides what is inside, by region; after the first pack draw a map of what each region holds |
| 2 | an island of 167 ha was missing | the border was made of districts, the island belongs to none | found by an agent whose six messages never arrived | lay the border over the aerial picture and look at every hole |
| 3 | files read while they were being written, or a minute before a newer one came | steps wrote in place; no word that a file is final | broken reads, one pack with old ground | write to another name, then rename; say "frozen" before others read |
| 4 | squares 5 to 7 m too high, humps beside slopes, quays like ramps | satellite heights hold trees and houses; an 8 m grid has no walls | repairs in rounds 1, 3 and 6 | check 20 known heights on the first day; quays, walls and stairs come in as lines |
| 5 | a finer layer for pavements raised the waves from 2,797 to 3,873 | noise of the source | dropped | count a fault over the whole city before and after a repair |
| 6 | palaces with 2.5 m per storey | the map's `height` was read as the ridge of the roof | all houses computed again | print the spread of derived sizes (storey, eave, width) and look at both ends |
| 7 | false walls along the river | walls of 8 m, measured from a foot under water, were set on top of the quay | found by the person | the top of a retaining wall meets the ground behind it; ride along the whole bank once |
| 8 | the aerial picture lay 90 m off | projection text without the shift between two map systems | caught by an overlay | use EPSG numbers; overlay at three corners |
| 9 | numbers outside 16 bits, four times | positions stored in small steps from the corner of a region | a pack stopped at step 13 | the writer refuses loudly (it does); try the farthest and the fullest region first |
| 10 | style of a house guessed right for only 54.5 percent of 156 houses | rule built on year and district | photographs of 1,120 houses had to be read | hold houses back and measure a rule before believing it |
| 11 | 240 requests in two minutes where 100 an hour are allowed | rules of the service read afterwards | blocked | read limits first, keep every answer on disk |
| 12 | a church 27.5 m to the eave, 17.6 on photographs | height data mix nave and tower (inferred) | still wrong in the packed house | compare heights of well-known houses with photographs |

### Geometry of the city

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 13 | bridge decks between -48 and +97 m | deck took the height of the ground below | several rounds | heights of a deck come from its two ends, like a taut string |
| 14 | a flyover fell 3.7 m in 12 m | decks within 9 m of each other were tied together | round 5 | tie only ways that share a point |
| 15 | holes beside models and under roofs on posts, 879 m2 and 194 light shafts | every model cut its own hole, nobody counted | | `pack_ground.holes()` after every pack |
| 16 | stairs, lamps, statues twice | model and map both bring them | | each model lists what it replaces |
| 17 | masts, metro entrances, people and cars on the carriageway or in each other | each kind was placed from its own source | came back in several rounds | one shared answer to "what ground is here", asked by all |
| 18 | one falls through a bridge, one skates through railings | collision shapes came from a coarser level without thin parts | up to 525 m2 at one landmark | collision shapes get a run of their own; send a moving body through |
| 19 | pictures from inside a house, taken for faults | camera places typed by hand | useless pictures | places from `pipeline/where.py` or `front_cam.py` |

### Picture

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 20 | all roofs black in the first picture of the whole city | shader read a house number as a direction | the small test city had not shown it | pack and look at the whole city as early as possible |
| 21 | blue shade "repaired", still there | wrong cause; the commit message said it worked | the search began again | no "repaired" without the same picture before and after |
| 22 | title page grey after a merge for speed | looked at only in one mode | caught just before publishing | after each merge one picture of each mode |
| 23 | the "jitter" the person saw in the trees was looked for in the wrong place | change of detail with distance was measured, the fault sat at the edges of the leaves | | repeat exactly what the person did, then measure |

### Browser and tablet

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 24 | the map crashed the person's tablet | textures and canvases of 351 to 503 MB | found by the person on the seventh day | 230 MB for tablets from the first day; ask for a try on the real device after version 1 |
| 25 | first load of 13 to 30 MB, promised were 11 to 12 | nobody measured after new parts came | wrong promise | a test adds up the first load |

### Tests

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 26 | version 1 ended with an error page after about a minute, all fast tests were green | four faults that only play reaches | in a published version | a ride of several minutes through the real page before every release (`tests/play_ride.mjs`) |
| 27 | endless loop under vaults, in all versions | the skater's numbers became invalid, the loop never ended | the page froze | robots ride at every landmark |
| 28 | "exit code 0" of a pack that had failed | the last command of the line was `tail` | the lead first believed it | `set -o pipefail`, or look for "all done" in the log |
| 29 | speed tests fail on a busy machine | they measured wall time | red tests without a fault | measure CPU time |

### Git and merging

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 30 | conflict marks committed | a helper script stopped half way | amended, not pushed | search for the marks before every commit |
| 31 | tools and tests overwrote three files of the real city and four finished models | fixed output paths | made again | a tool writes only below the folder in its variable, and prints it |
| 32 | libraries of different states (177 and 184 kinds) | single steps run alone | the page stopped with an error | table "what needs what" in `pack_all.sh`; run dependent steps together |
| 33 | folders for logs taken as parts of the city, three times | `pack.py` takes every folder in `pack/` | | logs and notes outside of it |

### Machine

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 34 | `pkill -f` ended the own shell and probably a colleague's pictures | programs were chosen by name | | stop by process number only |

### Agents

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 35 | messages to agents did not arrive | agents of a workflow take none | the missing island, late rules | speak through a script they all call, or a notes file |
| 36 | the chain builder, critic, improver was cut every time | too long for the first night | 62 of 106 landmarks compared with photographs only on 26 Dec | critic and improver in one; every stage commits |
| 37 | reports said "finished" where a look showed faults | builders look at places they chose | | the lead looks at three places of his own choice for each report |

### Publishing and law

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 38 | the host refused a version of 304 MiB in its fifth part | the limit of 256 MiB was not known | a new coder for meshes had to be written (117 to 60 MB) | read the limits of the host before choosing file formats |
| 39 | the host gives visitors no `.bin` and no `.glsl` files (error 415) | it serves only known types | found with a small test page before version 1 | publish a test page with one file of each type first; look at it signed out |
| 40 | credits and licence of the timetable missing until 26 Dec | source noted, licence not | late search | licence, author and date on the day of the download |
| 41 | a free licence (CC BY-SA) was called forbidden | the lead mixed "into the game" with "for looking" | the person had to correct it twice | say both cases apart |
| 42 | national law on pictures of the parliament found after publication | nobody had looked | open question for the person | look for protected buildings, coats of arms and freedom of panorama before modelling |
| 43 | invented plaques with invented dead people on real houses | generator for signs | removed | never invent persons on real houses |
| 44 | samples loaded from a site that shuts out AI programs | robots.txt read afterwards | source given up | robots.txt and terms first |
| 45 | a release can be built from a private folder | `DATA_DIR` still set in the shell | | `unset DATA_DIR` before `tools/release.mjs`, then compare the counts |

### Talking with the person

| # | What happened | Cause | Cost | Rule for next time |
|---|---|---|---|---|
| 46 | five messages without an answer, twice | one turn of the lead lasted hours | "Are you there" | work in the background, end the turn, answer first |
| 47 | an invented front for a place they know | no photograph, not marked as invented | "way too fancy. Where did you get that from" | mark what is invented; ask for a photograph |
| 48 | words nobody had explained, the link missing | the lead wrote as to a colleague | two more questions | plain words, the link in every message about a version |
| 49 | forecasts wrong in both directions | guessed | a promised version did not come | give a time only from a measured run |

## 7. Working with the person who ordered the game

### 7.1 What they decided, in general form

| Question | Decision | Default for the next city |
|---|---|---|
| Which part of the city? | all of the inner city on both banks, no suburbs | the same; show the border on a map |
| How good, how fast? | realistic, complete, fast; the time was one day, on its own, with any number of helpers | ask for time and usage allowance separately |
| Where do big files live? | 240 MB are too big for git; they come as a download | packed data outside git |
| Publishing | a private page; later they made it public themselves | private page; nothing private in it from the first version on |
| New rules or modes of play | none for now; first the city and the picture | the city first |
| Which places matter? | single houses, shops and landing stages they know, not only landmarks | ask for 10 to 20 of them |
| Age of photographs | newest first, ordinary houses and shops back to about ten years, landmarks any year, older ones where nothing else exists | the same |
| Licences | CC0, public domain and CC BY may go into the game; CC BY-SA only to look at | the same |
| How may a photograph be used? | open beside the design, "as an artist would"; no texture copied from it | the same |
| Street pictures of large map companies | not used, their terms forbid it | not used |
| Official aerial picture | welcome | use it if its licence allows |
| Things of today | a layer that can be exchanged for another year, with style and textures ([ERAS.md](../ERAS.md)) | keep it apart from the start |
| More models | about 45 further well-known buildings after the first 106 | ask for their list |
| Their own photographs | they say what is old or temporary in them; that is left out | ask it each time |
| Trailer | strong music, no text but the last card, start in full colour in the middle of the action, their camera path | ask before cutting |
| Stop | when the allowance runs short; first save, then record | a fixed hour to stop |

Never had to be asked: the engine, file formats, hero and enemy, tasks, budgets, tests, the choice of landmarks, the order of merging, how a version is built. Decide these alone and tell the result.

### 7.2 One message at the very start

It takes the person ten minutes and would have saved most of the questions of seven days. Send it once, begin with the defaults, do not wait for the answer.

```text
I start now. If you do not answer a point, I take what stands in brackets.
1. Border: which districts? [the inner city on the attached map, no suburbs]
2. Time and allowance: until when, and may I use it up? [three days, about eight helpers at once, a stop at <hour>]
3. On which device and in which browser will you play? [computer and tablet]
4. Which year should the city show? [today; photographs of houses not older than ten years]
5. Material: only free licences go into the game (CC0, public domain, CC BY with credit). Other free photographs
   only to look at. No pictures from map companies. Agreed? [yes]
6. Name 10 to 20 places you know well, not only sights: a shop, a house, a stop, a yard. If you have photographs
   of them, send them and say what has changed since. [I choose]
7. Hero, enemy, language and mood of the game? [I propose a hero that belongs to the city]
8. Published as a private page; new versions without asking each time? [yes]
9. Where may I keep about 15 GB of sources and 240 MB of finished data? [only in the workspace; it can be lost]
10. Some countries limit pictures of certain buildings. I will tell you what I find; you decide. [left out until then]
11. No paid services and no new accounts. [never without asking]
12. After each version: will you try it on your device and listen to the sound? I can do neither. [please]
13. How often shall I report? [after each version, and when something needs you]
```

### 7.3 How to report

- Short. First the link, then what is new, what is known to be wrong, what nobody has tried (real tablet, real graphics chip, sound).
- Pictures from the same camera as a photograph, both side by side.
- End with a numbered list of open points. On 28 December the person sent that list back as the next order.
- Answer a message before going on with the work, even if the answer is one sentence.
- Say how sure you are. "Repaired" needs a picture; "should work on your tablet" must say that it was tested in an emulation only.

What annoyed them: silence, the same question twice, an invented look of places they know, words without explanation, a wrong statement about a building.

What they found on their tablet within one message (the map crash, a sign on the wrong house, a restaurant that looked like a clothes shop, false walls, a blocked gangway) no team had found in five rounds. Ask for their eye early, not on the seventh day.
## 8. Pausing, limits, restarts

| Event | Lost | Taken up again by |
|---|---|---|
| 23 Dec 01:06, restart | running programs | the same agents, with their memory, within three minutes |
| 23 Dec 03:25, restart, noticed at 04:01 | the agents in worktrees could not be woken | ten new agents, each with the branch, the notes and the last words of its predecessor |
| 23 Dec 06:55, pause of three days | nothing | the lead, from the handover file; unmerged branches in a git bundle, the data as a zip file of 245 MB with the person |
| 28 Dec 07:05, allowance used up | nine hours and the reports of 24 agents | three finishing teams, whose briefs named what was left in each branch |
| 28 Dec 16:08, restart | mounts of the private builds, programs | `own_build` again; old locks of the picture queue go by themselves |
| 28 Dec 19:12, allowance used up | five hours | the same agents, with their memory |

What has to be saved where:

| Thing | Place | When |
|---|---|---|
| program, scripts, documents | git, pushed | agents commit after every repair, the lead pushes after every merge |
| state of the work | [HANDOVER.md](../HANDOVER.md): what is online, what each team has left, steps to run in order, what exists only on this machine | before every long step, not only at a pause |
| briefs and reports | `docs/handover/` | the brief before the start, the report on arrival |
| small helper programs | the repository | on the day they are written |
| readings of photographs and other work of agents | git, as text | at once |
| sources and build, 15 GB | nowhere; scripts load and build them again | tell the person that they can be lost |

To stop within an hour, as on 28 December: tell all teams the hour through `turn`. Twenty minutes before it everyone commits and writes down what is left. The lead merges what is tested and what does no harm, writes HANDOVER.md, pushes, compares the last commit with the server, and ends his own programs.

To begin again: `df -h`, `free -g`, `git worktree list`, `git log -5`; read HANDOVER.md; mount the private builds; take old notes out of `turn`; one picture as a test; only then new agents.

## 9. What it bought, where effort was wasted, how to staff a repeat

Hours and tokens of each run are in [01_story.md](01_story.md). What some of them bought:

| Work | Tokens written | Result | For one piece |
|---|---|---|---|
| review rounds 1 to 5, 19 owners | 4.2 million | 171 faults repaired | 24,000 |
| landmarks, all runs together | about 10 million, some logs counted twice | 141 models | about 70,000 |
| reading of photographs | 1.1 million | 1,120 houses | 1,000 |

Observed waste:

1. Houses, streets and landmarks were built before the heights were final. That cost a run of three agents that only set models on new ground, and one more full pack.
2. At least ten full or nearly full packs in two working days. One of them needed 37 minutes to show that a number was too large for its field. Try the farthest and the fullest region first.
3. The first night: 43 starts, 2 reports. Ten successors had to read again what their predecessors had known.
4. The seventh day: 24 agents were cut off together, six of them had only just started.

My proposal for a repeat (inferred from the above, not tried):

| Stage | Agents at once | Roles |
|---|---|---|
| questions, sources, border, law | 2 | searcher, sceptic |
| one square kilometre, online | 3 | ground, houses, streets; the lead has the engine |
| whole city, then the freeze of heights | 4 | ground, houses, things and trees, transport |
| styles of ordinary houses | 2 | readers of photographs, the second one blind |
| landmarks | 4, then 2 | modellers with three or four models each, then critics who repair |
| street life, words, tasks | 4 | owners of parts, then critics who repair |
| three review rounds | 5 | four owners of areas and one visitor |

Between the stages the lead merges, packs, publishes, and looks. When a stage is finished: [09_plan.md](09_plan.md).

## 10. What another city needs

| Part | File and line | What it is for Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| folders of the machine | `pipeline/common.py:16-17`, `pipeline/pack_all.sh:20-21`, `tools/facade.mjs:13`, `tools/serve.mjs:11-12`, `tools/release.mjs:15`; 21 files in `tests/` | `/home/user/budapest-raw`, `/home/user/budapest-build`, the path of the checkout | VALUE | find all with `grep -rlE "/home/user/" pipeline tools tests`; without new names two cities write into one folder | small |
| helpers for teams | `docs/handover/round6/scripts/` | paths of a scratch folder inside | VALUE | one variable for the scratch folder, `turn` from section 3.6 added | small |
| picture queue | `tools/shot.mjs:15-50` | 3 browsers, 4.5 GB free | VALUE | about one browser for 5 GB of memory (inferred) | small |
| limits of the host | `tools/release.mjs:21` | 512 files, 256 MiB | KEEP | VALUE on another host | small |
| places by street name | `pipeline/where.py:26` and `:38` | the "centre" is the point 600 m east of the origin; names must match exactly | VALUE | set the centre of the new city | small |
| houses by address | `docs/handover/round6/scripts/addr.py` | "street number", inner area only | KEEP | the number stands last in every country | small |
| list of free photographs | `docs/handover/round6/scripts/near_photos.py` reads `commons.tsv` (7.8 MB), not in the repository | place, year and licence of photographs of Budapest | NEW | query the open catalogue again for the new city | small |
| places, ids and faults in area briefs | `docs/handover/round6/*.md` | streets and houses of Budapest | NEW | after the first pack, from pictures | medium |
| years, licences, law on pictures of buildings | section 7.1 | rules of the person, a national act | NEW | research before modelling | small |

### Other kinds of city

The way of working does not depend on the city, except here:

| City | What changes in the work |
|---|---|
| another script | names in briefs, in `where.py` and in searches are typed exactly as the map writes them. One agent must be able to read the signs |
| poor map data | more is guessed: more readers of photographs, earlier; test the rule for styles on held-back houses in the first week |
| few free photographs | ask the person for their own; mark a front without a photograph as invented |
| other law on pictures of buildings | it may decide which landmarks can be modelled (inferred); settle it before the list of landmarks |
| no timetable | ask the person how often things run |
| much larger area | the time of a pack grows with the regions (inferred): 278 regions took 34 to 43 minutes. Keep the size limit of the host in mind |
| hills, sea coast, towers, left-hand traffic, southern hemisphere, high altitude, other climate | nothing in the organisation; for the limits in the code see chapters 4, 6 and 7 |

