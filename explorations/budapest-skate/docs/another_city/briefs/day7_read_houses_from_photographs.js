export const meta = {
  name: 'read-houses-from-photographs',
  description: 'Six readers describe 1,484 Budapest houses in words from photographs of 2016 to 2026; two others read a part again, blind, and settle differences',
  phases: [
    { title: 'Read', detail: 'six readers, one sector of the city each' },
    { title: 'Check', detail: 'two blind second readings, comparison, decisions' },
  ],
}
const S = '/tmp/claude-0/s/116568036333/scratchpad/v6/read'
const PY = '/home/user/budapest-raw/venv/bin/python'
const READ = {
  type: 'object',
  properties: {
    batch: { type: 'number' },
    houses: { type: 'number', description: 'lines written' },
    unusable: { type: 'number', description: 'houses with label x' },
    wrong_house: { type: 'array', items: { type: 'string' }, description: 'numbers of houses whose photograph clearly shows another house than the address says, with the reason' },
    hard: { type: 'array', items: { type: 'string' }, description: 'what was hard to decide, by kind of house, and how you decided it' },
    seen: { type: 'string', description: 'what you noticed about these streets that a designer of the game should know: common kinds of windows, colours, shops, roofs, in words with rough counts' },
    problems: { type: 'string' },
  },
  required: ['batch', 'houses', 'unusable', 'wrong_house', 'hard', 'seen', 'problems'],
}
const CHECK = {
  type: 'object',
  properties: {
    read_again: { type: 'number' },
    style_agrees: { type: 'string', description: 'share of the same style letter before the decision, for each reader and in all, with numbers of houses' },
    colour_agrees: { type: 'string' },
    storeys_agree: { type: 'string' },
    first_reader_wrong: { type: 'string', description: 'of the differences: how often the first reader was wrong, how often you, how often both readings are defensible' },
    hidden: { type: 'string', description: 'comparison with the readings of last week for the houses that were hidden in the batches' },
    systematic: { type: 'array', items: { type: 'string' }, description: 'mistakes that a reader makes again and again, with the rule to put them right and the numbers of the houses concerned' },
    corrected: { type: 'array', items: { type: 'string' }, description: 'lines corrected, as "number: old label -> new label, why"' },
    verdict: { type: 'string' },
  },
  required: ['read_again', 'style_agrees', 'colour_agrees', 'storeys_agree', 'first_reader_wrong', 'hidden', 'systematic', 'corrected', 'verdict'],
}
phase('Read')
const readers = await parallel([0, 1, 2, 3, 4, 5].map(k => () => agent(
  `You describe houses of Budapest in words from photographs, for a game that shows the city as it is at the end of 2026. Read ${S}/README.md first: it says what to look at, what to write and in which words. You are the reader of batch ${k}: the sheets ${S}/sheets/${k}_000.jpg, ${k}_001.jpg and so on (about 47 sheets, about 265 houses; the list is in ${S}/plan.json as [batch, sheet, [[house, photograph], ...]], the houses in ${S}/list.json). ` +
  `Look at every sheet yourself with the Read tool, two or three sheets in one message, and write your lines into ${S}/out_${k}.tsv after each of them. The sheets appear one after the other while the photographs are being loaded (finished at about 06:35 UTC); if the next is not there yet, wait with "sleep 50" and look again, never longer in one command. ` +
  `If a photograph is too small to decide something important, the file itself is in ${S}/pics/small500 (500 pixels wide; the name is made by commons.key(title), see /home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref/commons.py). Load nothing from the network. Some houses in your batch were read before by somebody else; you will not be told which, and you must not look for them in the repository. ` +
  `Every ten sheets and at the end run "${PY} ${S}/orders.py ${k}" and put right what it reports. Change no other file. Work through all sheets of your batch; do not stop early and do not guess a house that you have not looked at. Your answer is the report in the given form.`,
  { label: `read:${k}`, phase: 'Read', schema: READ })))
log(`read: ${readers.filter(Boolean).map(r => `${r.batch}: ${r.houses} houses, ${r.unusable} without a front`).join('; ')}`)
phase('Check')
const checks = await parallel([0, 1].map(c => () => agent(
  `Six readers have described about 1,590 houses of Budapest in words from photographs, for a game. You check how far one can trust them. Read ${S}/README.md first (the guide that they had). The readings are in ${S}/out_0.tsv to out_5.tsv, the houses in ${S}/list.json, the sheets in ${S}/sheets and their contents in ${S}/plan.json ([batch, sheet, [[house, photograph], ...]]). ` +
  `Your batches are ${c === 0 ? '0, 1 and 2' : '3, 4 and 5'}. Step 1: with a small script choose by chance (fixed seed ${c + 11}) seven sheets of each of your batches, and print their names only, not the readings. Look at them and write your own reading of all houses on them into ${S}/again_${c}.tsv in the same form, BEFORE you open any out file. ` +
  `Step 2: compare by script: same style letter, same colour letter (count neighbours such as W and G, C and B, B and G, Y and O, G and D apart, as near), same number of storeys (or one apart), for each reader and in all. Step 3: look at every house again where the style differs or the storeys differ by more than one, decide who is right, and correct the line in the out file if the reader was wrong (write to a new file and rename it; keep a copy out_<k>.before.tsv). ` +
  `Step 4: if a reader makes the same mistake again and again, look at all lines of that reader that may have it and correct them. Step 5: in list.json the entries with "check": true were read last week by others; their labels are in /home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref/seen_colours.txt (id|label|address). Compare the ones in your batches, look at the differences and say who is right. ` +
  `Step 6: run "${PY} ${S}/orders.py <batch>" for your batches. Then look at the words: take forty houses by chance and compare the words with the photograph; anything that says something false or that the program would misunderstand is to be put right, and if it is frequent, in all lines. Change nothing outside ${S}. Load nothing from the network. Report honestly, with numbers; the shares before your corrections are the ones that count.`,
  { label: `check:${c}`, phase: 'Check', schema: CHECK })))
return { readers, checks }