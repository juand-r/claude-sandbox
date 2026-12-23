// Mouse, fingers and keyboard. Moves the camera, presses the keys of the game and
// tells the inspector where the pointer is.

export const KEY = { left: 1, right: 2, down: 4, turn: 8, drop: 16, start: 32 };
const KEY_CODES = {
  ArrowLeft: KEY.left, ArrowRight: KEY.right, ArrowDown: KEY.down, ArrowUp: KEY.turn, Space: KEY.drop, Enter: KEY.start,
  KeyA: KEY.left, KeyD: KEY.right, KeyS: KEY.down, KeyW: KEY.turn,
};
const TAP_DISTANCE = 7, TAP_TIME = 0.35;         // pixels, seconds: anything longer is a drag
const DOUBLE_TIME = 0.32, DOUBLE_DISTANCE = 32;
const KEY_ZOOM = 1.6;
const PUSH = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }, PUSH_BY = 150;      // with Shift the arrows move the chip, by so many pixels
const WHEEL = 0.0016, PINCH_WHEEL = 0.011;       // zoom per pixel of wheel movement, and of a touchpad pinch

const seconds = (event) => event.timeStamp / 1000;
/** Buttons and text fields keep their own keys. */
const typing = (target) => target.closest?.("input, textarea, select, [contenteditable]");
const onButton = (target) => target.closest?.("button, a, [role=slider]");

/** `on`: { keys(bits), key(event), down(), tap(x, y, touch), double(x, y), hover(x, y), leave(), touch(), used() }.
 *  down() is called for every press. If it returns true, the press has had its effect and is not a tap any more. */
export function listen(stage, camera, on) {
  const fingers = new Map();
  let start = null, lastTap = null;
  const at = (event) => { const r = stage.getBoundingClientRect(); return [event.clientX - r.left, event.clientY - r.top]; };
  const points = () => [...fingers.values()].slice(0, 2);

  stage.addEventListener("pointerdown", (event) => {
    if (event.button > 0) return;
    stage.setPointerCapture(event.pointerId);
    document.activeElement?.blur?.();              // so that the space bar plays the game again
    fingers.set(event.pointerId, at(event));
    const spent = on.down();
    camera.hold(points());
    start = fingers.size === 1 && !spent ? { time: seconds(event), at: at(event), moved: false } : null;
    if (event.pointerType === "touch") on.touch();
    on.leave();
  });
  stage.addEventListener("pointermove", (event) => {
    if (!fingers.has(event.pointerId)) { if (event.pointerType !== "touch") on.hover(...at(event)); return; }
    fingers.set(event.pointerId, at(event));
    if (start && !start.moved) {
      const [x, y] = at(event);
      if (Math.hypot(x - start.at[0], y - start.at[1]) < TAP_DISTANCE) return;
      start.moved = true;
      camera.hold(points());                       // begin here, without a jump
      on.used();
      stage.classList.add("dragging");
    }
    camera.drag(points(), seconds(event));
    if (fingers.size > 1) on.used();
  });
  const up = (event) => {
    if (!fingers.delete(event.pointerId)) return;
    if (fingers.size) { camera.hold(points()); return; }
    stage.classList.remove("dragging");
    if (start && !start.moved) {
      camera.hold([]);
      const [x, y] = at(event), time = seconds(event);
      if (event.type === "pointerup" && time - start.time < TAP_TIME) {
        if (lastTap && time - lastTap.time < DOUBLE_TIME && Math.hypot(x - lastTap.x, y - lastTap.y) < DOUBLE_DISTANCE) {
          on.double(x, y);
          lastTap = null;
        } else { on.tap(x, y, event.pointerType === "touch"); lastTap = { time, x, y }; }
      }
    } else camera.release(seconds(event));
    start = null;
  };
  stage.addEventListener("pointerup", up);
  stage.addEventListener("pointercancel", up);
  stage.addEventListener("pointerleave", () => { if (!fingers.size) on.leave(); });
  stage.addEventListener("contextmenu", (event) => event.preventDefault());

  stage.addEventListener("wheel", (event) => {
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 18 : event.deltaMode === 2 ? innerHeight : 1;      // lines, pages, pixels
    camera.zoomBy(Math.exp(-event.deltaY * unit * (event.ctrlKey ? PINCH_WHEEL : WHEEL)), ...at(event));
    on.used();
  }, { passive: false });
  // A pinch on a touchpad in Safari.
  let pinch = 1;
  stage.addEventListener("gesturestart", (event) => { event.preventDefault(); pinch = 1; });
  stage.addEventListener("gesturechange", (event) => { event.preventDefault(); camera.zoomBy(event.scale / pinch, ...at(event)); pinch = event.scale; on.used(); });

  // -- keyboard ----------------------------------------------------------------
  let down = 0;
  const change = (bits) => { if (bits !== down) { down = bits; on.keys(down); } };
  addEventListener("keydown", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || typing(event.target)) return;
    const bit = KEY_CODES[event.code], push = event.shiftKey && PUSH[event.code];
    if (push) {
      event.preventDefault();
      on.used();
      camera.push(...push.map((v) => v * PUSH_BY));
      return;
    }
    if (bit && !(onButton(event.target) && (event.code === "Space" || event.code === "Enter"))) {
      event.preventDefault();                      // arrows and space must not scroll
      change(down | bit);
      return;
    }
    if (event.key === "+" || event.key === "=") camera.zoomBy(KEY_ZOOM); else if (event.key === "-" || event.key === "_") camera.zoomBy(1 / KEY_ZOOM); else { on.key(event); return; }
    on.used();
  });
  addEventListener("keyup", (event) => { const bit = KEY_CODES[event.code]; if (bit) change(down & ~bit); });
  addEventListener("blur", () => change(0));
  // Who uses a button or the slider with the mouse wants to go on playing with the keys. Who
  // reaches them with the keyboard keeps the focus.
  addEventListener("pointerup", () => document.activeElement?.closest("button, a, [role=slider], [type=range]")?.blur());
}

/** A button on the screen that is one key of the game while it is held. */
export function holdButton(button, press) {
  button.addEventListener("pointerdown", (event) => { event.preventDefault(); button.setPointerCapture(event.pointerId); press(true); });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) button.addEventListener(type, () => press(false));
  button.addEventListener("contextmenu", (event) => event.preventDefault());
}
