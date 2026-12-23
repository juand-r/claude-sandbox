// Why is this pixel lit? First version: the words only. See docs/PAGE_MODULES.md.
import { unlessCancelled } from "./past.js";
import { el } from "./ui.js";

export function installAnswers(page) {
  const { past, travel, ui, lenses, taps } = page;
  let asked = null, story = null, results = new Map(), draw = () => {};
  ui.addPanel("why", "Why?", (body) => { draw = () => body.replaceChildren(...content()); draw(); });
  const content = () => !story ? [el("p", { textContent: "Looking for the reason" })] : [
    el("h3", { textContent: story.question }), el("p", { textContent: story.answer }),
    el("ol", {}, ...story.steps.map((step) => el("li", {}, el("p", { textContent: step.text }), el("code", { textContent: step.code }), el("p", { textContent: results.get(step)?.text ?? "" })))),
  ];
  lenses.add("answer", {
    async open({ x, y }) {
      page.machine.paused = true;
      [story, results] = [null, new Map()];
      if (ui.open !== "why") ui.openPanel("why"); else draw();
      try {
        story = await (asked = past.story(travel.cycle, { x, y }));
        draw();
        for (const step of story.steps) { results.set(step, await (asked = past.check(story, step))); draw(); }
      } catch (error) { unlessCancelled(error); }
    },
    close() { asked?.cancel(); if (ui.open === "why") ui.closePanel(); },
  });
  taps.push((thing) => {
    if (!thing?.pixel) return false;
    lenses.open("answer", { x: thing.pixel[0], y: thing.pixel[1] });
    return true;
  });
  return { get story() { return story; } };
}
