// Puts the page into one file:   node web/build.mjs [standin|build] [output file]
//
// Everything is inside: styles, fonts, modules, data (gzipped, base64) and the
// WebAssembly engines. The page then needs no server and makes no requests. The
// modules are joined by the small bundler below, which knows exactly the import and
// export forms used in this project and stops at any other.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import { collect } from "./files.mjs";

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, "..");
const IDENTIFIER = "[A-Za-z_$][\\w$]*";

/** One script from a module and all modules it imports. Every module becomes a function
 *  that returns its exports; `entry` itself stays at the top level, because it awaits. */
export function bundle(entry) {
  const order = [], state = new Map();               // file -> "open" while its imports are followed, then its text
  const names = (list, separator) => list.split(",").map((s) => s.trim()).filter(Boolean).map((s) => s.replace(/\s+as\s+/, separator)).join(", ");
  const id = (file) => JSON.stringify(relative(ROOT, file));
  const visit = (file) => {
    if (state.get(file) === "open") throw new Error(`Circular import through ${file}`);
    if (state.has(file)) return;
    state.set(file, "open");
    const exported = [];
    let text = readFileSync(file, "utf8");
    const take = (from) => {
      if (!from.startsWith(".")) throw new Error(`${file} imports "${from}", which cannot be part of the page`);
      const other = resolve(dirname(file), from);
      visit(other);
      return `$modules[${id(other)}]`;
    };
    text = text.replace(/^import\s+(.+?)\s+from\s+"([^"]+)";?/gms, (_, what, from) => {
      if (/^\{.*\}$/s.test(what)) return `const { ${names(what.slice(1, -1), ": ")} } = ${take(from)};`;
      const all = new RegExp(`^\\*\\s+as\\s+(${IDENTIFIER})$`).exec(what);
      if (!all) throw new Error(`${file}: this form of import is not supported: ${what}`);
      return `const ${all[1]} = ${take(from)};`;
    });
    text = text.replace(/^export\s*\{([^}]*)\}\s*from\s+"([^"]+)";?/gm, (_, list, from) => {
      const m = take(from);
      for (const s of list.split(",").map((v) => v.trim()).filter(Boolean)) { const [a, b = a] = s.split(/\s+as\s+/); exported.push(`${b}: ${m}.${a}`); }
      return "";
    });
    text = text.replace(/^export\s*\{([^}]*)\};?/gm, (_, list) => {
      for (const s of list.split(",").map((v) => v.trim()).filter(Boolean)) { const [a, b = a] = s.split(/\s+as\s+/); exported.push(`${b}: ${a}`); }
      return "";
    });
    text = text.replace(new RegExp(`^export\\s+((?:async\\s+)?function\\*?|class|const|let)\\s+(${IDENTIFIER})`, "gm"), (_, kind, name) => { exported.push(name); return `${kind} ${name}`; });
    // `export const A = 1, B = 2;` declares more names; find them so that none is lost.
    for (const m of readFileSync(file, "utf8").matchAll(/^export const (.*)$/gm)) for (const more of topLevelNames(m[1])) if (!exported.includes(more)) exported.push(more);
    const left = /^\s*(import|export)\b(?!\.meta|\()/m.exec(text);
    if (left) throw new Error(`${file}: cannot bundle this line: ${text.slice(left.index, left.index + 90)}`);
    state.set(file, text);
    order.push({ file, text, exported });
  };
  visit(resolve(entry));
  return "\"use strict\";\nconst $modules = {};\n" + order.map(({ file, text, exported }, i) =>
    i === order.length - 1 ? `// ${relative(ROOT, file)}\n${text}` : `// ${relative(ROOT, file)}\n$modules[${id(file)}] = (() => {\n${text}\nreturn { ${exported.join(", ")} };\n})();\n`).join("\n");
}

/** Names declared by the text after `const` in "A = [1, 2], B = f(3);", as far as they stand on this line. */
function topLevelNames(text) {
  const out = [];
  let depth = 0, start = true, quote = null;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quote) { if (c === "\\") i++; else if (c === quote) quote = null; continue; }
    if (text.startsWith("//", i) || (c === ";" && depth === 0)) break;
    if (start && depth === 0) { const m = new RegExp(`^\\s*(${IDENTIFIER})\\s*=(?![=>])`).exec(text.slice(i)); if (m) out.push(m[1]); start = false; }
    if (c === '"' || c === "'" || c === "`") quote = c;
    else if ("([{".includes(c)) depth++; else if (")]}".includes(c)) depth--;
    else if (c === "," && depth === 0) start = true;
  }
  return out;
}

/** The whole page as one text. */
export function page(which) {
  const read = (name) => readFileSync(join(HERE, name)), base64 = (buffer) => buffer.toString("base64");
  const files = Object.fromEntries(Object.entries(collect(which)).map(([name, data]) => [name, base64(gzipSync(data, { level: 9 }))]));
  const style = (name) => read(name).toString().replace(/url\(([^)]+\.woff2)\)/g, (_, font) => `url(data:font/woff2;base64,${base64(read(font))})`);
  const swap = (html, from, to) => { if (!html.includes(from)) throw new Error(`index.html has no ${from}`); return html.replace(from, () => to); };
  let html = read("index.html").toString();
  html = html.replace(/<link rel="stylesheet" href="([^"]+)">/g, (_, name) => `<style>\n${style(name)}</style>`);
  // "</script" inside a script would end it.
  const inPage = (text) => text.replaceAll("</script", "<\\/script"), script = (name) => bundle(join(HERE, "src", name));
  html = swap(html, '<script type="module" src="src/main.js"></script>', `<script>globalThis.GLASS_FILES = ${JSON.stringify(files)};\nglobalThis.GLASS_WORKERS = ${inPage(JSON.stringify({ past: script("past-worker.js"), alone: script("alone-worker.js") }))};</script>\n<script type="module">\n${inPage(script("main.js"))}</script>`);
  return html;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const which = process.argv[2] ?? "build", out = resolve(process.argv[3] ?? join(ROOT, "dist", "index.html"));
  const html = page(which);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, html);
  console.log(`${relative(process.cwd(), out)}: ${(html.length / 1e6).toFixed(2)} MB with the "${which}" data`);
}
