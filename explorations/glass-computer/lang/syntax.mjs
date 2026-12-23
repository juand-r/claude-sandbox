// Reads the source text of a Pane program and builds its syntax tree.
//
// The tree says only what is written, not what it means: names are not looked
// up here. The compiler (check.mjs) and the interpreter in tests/lang/ both
// start from this tree and share nothing else.
//
//   program      { source, declarations, statements }
//   declaration  { kind, name, line, doc, ... }
//     const      value
//     var        elem ("bytes", "halves", "words" or null for a single number), count, value, id
//     table      elem, values
//     fun        params, body
//   statement    { kind, id, fn, line, text, doc, parent, ... }
//     assign     name, op ("=", "+=" or "-="), value
//     store      name, index, op, value
//     if, elif   cond, body, next (an elif or else statement, or null)
//     else       body
//     while      cond, body
//     for        name, from, to, body
//     return     value or null
//     call       call (an expression)
//     break, continue
//     init       name                 start value of a global variable
//   expression   { kind, line, ... }
//     number     value
//     name       name
//     index      name, index
//     call       name, args
//     unary      op ("-", "~", "not"), arg
//     binary     op, left, right
//
// program.statements lists all statements in the order of the text; id is the
// place in that list. value, count and next are null where nothing is written.

/** What is wrong with a program: line (from 1), message ("line 3: ...") and
 *  text (the message without the line). */
export class PaneError extends Error {
  constructor(line, text) {
    super(`line ${line}: ${text}`);
    this.name = "PaneError";
    this.line = line;
    this.text = text;
  }
}

export const MAX_PARAMETERS = 6;               // as many as there are registers for arguments

const KINDS = ["bytes", "halves", "words"];
const KEYWORDS = new Set([...KINDS, "const", "var", "table", "fun", "if", "elif", "else", "while", "for", "in",
  "return", "break", "continue", "and", "or", "not"]);

// ------------------------------------------------------------ tokens

const SPACE = / +/y;
const NUMBER = /[0-9][0-9A-Za-z_]*/y;
const NAME = /[A-Za-z_][A-Za-z0-9_]*/y;
const OPERATOR = />>>|<<|>>|<=|>=|==|!=|\+=|-=|\.\.|[-+*/%&|^~<>=()[\]:,]/y;

// Things people know from other languages and from mathematics, and what to write in Pane.
const INSTEAD = {
  "&&": '"and"', "||": '"or"', "===": "==", "!==": "!=", "<>": "!=", "=>": ">=", "=<": "<=",
  "×": "*", "÷": "/", "≤": "<=", "≥": ">=", "≠": "!=",
};
const FOREIGN = [
  [/&&|\|\||===|!==|<>|=>|=<|[×÷≤≥≠]/y, ([sign]) => `write ${INSTEAD[sign]} instead of ${sign}`],
  [/!(?!=)/y, () => `write "not" instead of !`],
  [/[\u2212\u2013\u2014]/y, () => "this is a printed dash; type the minus sign of the keyboard instead"],
  [/\?/y, () => "Pane has no ? to choose between two values; write an if and an else block"],
  [/\/[/*]/y, () => "a comment starts with #, and a single / divides"],
  [/\*\*/y, () => "Pane has no ** for powers; multiply, or shift with << for powers of two"],
  [/\+\+/y, () => "write += 1 instead of ++"],
  [/(\*|\/|%|&|\||\^|<<|>>>?)=(?!=)/y, m => `of these signs Pane has only =, += and -=; write x = x ${m[1]} 2 instead of x ${m[1]}= 2`],
  [/["'`“”„‘’]/y, () => "Pane has no text, only numbers"],
  [/;/y, () => "write one statement per line, without ;"],
  [/[{}]/y, () => "a block is marked by indentation, not by { }"],
  [/\.\.\./y, () => "write two dots, not three: for i in 0..10:"],
  [/\.\d/y, () => "Pane has only whole numbers"],
  [/\.(?=[A-Za-z_])/y, () => "a name cannot have a dot in it; write _ instead"],
  [/(?![A-Za-z])\p{Letter}/uy, ([letter]) => `names are made of the letters a to z, digits and _, without ${letter}`],
  [/\t/y, () => "use spaces, not tabs"],
];

const LARGEST = 2147483647;

function numberValue(text, line) {
  const digits = text.toLowerCase();
  if (!/^(0x[0-9a-f]+(_[0-9a-f]+)*|0b[01]+(_[01]+)*|[0-9]+(_[0-9]+)*)$/.test(digits)) {
    throw new PaneError(line, `"${text}" is neither a number nor a name; names start with a letter`);
  }
  const value = Number(digits.replaceAll("_", ""));
  if (/^0[xb]/.test(digits)) {
    if (value > 0xFFFFFFFF) throw new PaneError(line, `${text} has more than 32 bits`);
    return value | 0;
  }
  // 2147483648 is right only behind a minus sign. The parser looks after that.
  if (value > LARGEST + 1) throw new PaneError(line, `${text} is too large; numbers go up to ${LARGEST}`);
  return value;
}

/** Cuts the text into tokens { kind, text, line, value }. kind is number, name,
 *  word (a keyword), op, newline, indent, dedent or end. Also returns, for
 *  every line, the code without the comment, and the comment. */
function tokenize(source) {
  const tokens = [], code = [""], comments = [null];       // lines count from 1
  const add = (kind, text, line, value) => tokens.push({ kind, text, line, value });
  const indents = [0];                                     // of the open blocks
  let continued = false;                                   // did the line before end with a comma?

  // Some programs put an invisible mark (U+FEFF) at the start of every file.
  source.replace(/^\uFEFF/, "").split(/\r?\n/).forEach((full, index) => {
    const line = index + 1;
    const hash = full.indexOf("#");
    const text = (hash < 0 ? full : full.slice(0, hash)).replace(/[ \t]+$/, "");
    const indent = text.search(/[^ ]|$/);
    code.push(text.slice(indent));
    comments.push(hash < 0 ? null : full.slice(hash).replace(/^#+/, "").trim());
    if (text === "") return;
    if (text[indent] === "\t") throw new PaneError(line, "indent with spaces, not with tabs");
    if (!continued) {
      if (indent > indents.at(-1)) {
        if (indents.length > DEEPEST_BLOCK) throw new PaneError(line, `more than ${DEEPEST_BLOCK} blocks stand inside each other here; put some of them into a function of their own`);
        indents.push(indent);
        add("indent", "", line);
      } else if (!indents.includes(indent)) {
        const fitting = indents.join(", ").replace(/, (\d+)$/, " or $1");
        throw new PaneError(line, `this line starts after ${indent} spaces, which fits no block above; ${fitting} would fit`);
      }
      while (indent < indents.at(-1)) {
        indents.pop();
        add("dedent", "", line);
      }
    }

    let at = indent;
    const match = pattern => {
      pattern.lastIndex = at;
      return pattern.exec(text);
    };
    while (at < text.length) {
      let m;
      if ((m = match(SPACE))) {
        at += m[0].length;
        continue;
      }
      for (const [pattern, advice] of FOREIGN) {
        if ((m = match(pattern))) throw new PaneError(line, advice(m));
      }
      if ((m = match(NUMBER))) {
        add("number", m[0], line, numberValue(m[0], line));
      } else if ((m = match(NAME))) {
        if (m[0].startsWith("_")) throw new PaneError(line, `"${m[0]}": names start with a letter`);
        add(KEYWORDS.has(m[0]) ? "word" : "name", m[0], line);
      } else if ((m = match(OPERATOR))) {
        add("op", m[0], line);
      } else {
        const [character] = text.slice(at), number = character.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
        const isInvisible = /[\p{Separator}\p{Other}]/u.test(character);
        throw new PaneError(line, isInvisible ? `there is an invisible character here (U+${number}); delete it, and type a space if one is needed`
          : `the character "${character}" has no meaning in Pane`);
      }
      at += m[0].length;
    }
    continued = tokens.at(-1).text === ",";
    if (!continued) add("newline", "", line);
  });

  const last = tokens.at(-1)?.line ?? 1;
  if (continued) throw new PaneError(last, "the line ends with a comma, but nothing follows");
  for (let i = 1; i < indents.length; i++) add("dedent", "", last);
  add("end", "", last);
  return { tokens, code, comments };
}

// ------------------------------------------------------------ parser

const COMPARISONS = ["==", "!=", "<", "<=", ">", ">="];
const LEVELS = [["|"], ["^"], ["&"], ["<<", ">>", ">>>"], ["+", "-"], ["*", "/", "%"]];      // from weak to strong
const NO_PARENT = -1;
// Limits for one expression. The compiler calls itself for every part of a part, and
// JavaScript allows only so many calls inside calls.
// The compiler follows parts inside parts, and functions that call functions, by
// recursion. These limits keep it from going too deep.
const DEEPEST_NESTING = 100;                   // of parentheses, indices and arguments
const DEEPEST_BLOCK = 100;                     // blocks inside each other
const MOST_OPERATORS = 300;                    // in one expression
const MOST_FUNCTIONS = 500;

class Parser {
  constructor(source) {
    this.source = source;
    Object.assign(this, tokenize(source));
    this.at = 0;
    this.statements = [];
    this.functionName = null;
    this.functions = 0;                                      // so far
    this.nesting = 0;                                        // open expressions inside expressions
    this.operators = 0;                                      // so far in the outermost of them
  }

  // ---- looking at tokens

  get token() {
    return this.tokens[this.at];
  }

  is(...texts) {
    const { kind, text } = this.token;
    return (kind === "op" || kind === "word") && texts.includes(text);
  }

  /** Steps over the current token and returns it. */
  next() {
    return this.tokens[this.at++];
  }

  accept(text) {
    if (!this.is(text)) return false;
    this.at++;
    return true;
  }

  fail(text, line = this.token.line) {
    throw new PaneError(line, text);
  }

  expect(text, message) {
    if (!this.accept(text)) this.fail(message);
  }

  /** The current token, in words. */
  found() {
    return this.token.kind === "newline" ? "the end of the line" : `"${this.token.text}"`;
  }

  name(what) {
    if (this.token.kind === "word") this.fail(`"${this.token.text}" has a fixed meaning in Pane and cannot be the name of ${what}`);
    if (this.token.kind !== "name") this.fail(`the name of ${what} is missing before ${this.found()}`);
    return this.next().text;
  }

  // ---- comments and texts

  /** The comment at the end of the line, or else the comment lines directly above it. */
  docOf(line) {
    if (this.comments[line] !== null) return this.comments[line];
    const above = [];
    for (let k = line - 1; k > 0 && this.code[k] === "" && this.comments[k] !== null; k--) above.unshift(this.comments[k]);
    return above.join(" ").trim();
  }

  /** The code from the current token to the end of its statement, in one line. */
  textFromHere() {
    let end = this.at;
    while (this.tokens[end].kind !== "newline") end++;
    return this.code.slice(this.token.line, this.tokens[end].line + 1).filter(s => s !== "").join(" ");
  }

  // ---- declarations

  program() {
    const declarations = [];
    while (this.token.kind !== "end") declarations.push(this.declaration());
    return { source: this.source, declarations, statements: this.statements };
  }

  declaration() {
    const { kind, text, line } = this.token;
    const doc = this.docOf(line);
    if (kind === "indent") this.fail("this line is indented, but it belongs to no block; start it at the left margin");
    if (this.is("const")) return { kind: "const", line, doc, ...this.constant() };
    if (this.is("var")) return { kind: "var", line, doc, ...this.variable() };
    if (this.is("table")) return { kind: "table", line, doc, ...this.table() };
    if (this.is("fun")) return { kind: "fun", line, doc, ...this.func() };
    if (kind === "name" && ["def", "func", "function", "fn"].includes(text)) this.fail("a function starts with the word fun");
    return this.fail("only const, var, table and fun can stand at the left margin; indent this line to put it into a function");
  }

  constant() {
    this.next();
    const name = this.name("a constant");
    this.expect("=", `a constant needs a value: const ${name} = 10`);
    const value = this.expression();
    this.endOfStatement();
    return { name, value };
  }

  variable() {
    const start = this.at;
    this.next();
    const name = this.name("a variable");
    let elem = null, count = null, value = null, id = null;
    if (this.is(...KINDS)) {
      elem = this.next().text;
      this.expect("[", `say how many elements the array has: var ${name} ${elem}[10]`);
      count = this.expression();
      this.closeIndex(name);
      if (this.is("=")) this.fail("an array starts with zeros; fill it in a function, or make it a table if it never changes");
    } else if (this.is("=")) {
      this.at = start;
      id = this.begin("init", NO_PARENT, "_start").id;       // so that its text starts with "var"
      this.statements[id].name = name;
      this.at = start + 3;                                    // var, name, =
      value = this.expression();
    }
    if (this.is("[") || (this.token.kind === "name" && this.tokens[this.at + 1].text === "[")) {
      this.fail(`say how large an element is: var ${name} bytes[10], halves[10] or words[10]`);
    }
    if (this.is(",")) this.fail("declare one variable per line");
    this.endOfStatement();
    return { name, elem, count, value, id };
  }

  table() {
    this.next();
    const name = this.name("a table");
    if (!this.is(...KINDS)) this.fail(`say how large the numbers are: table ${name} bytes = 1, 2, 3 (or halves, or words)`);
    const elem = this.next().text;
    if (this.is("[")) this.fail(`a table is as long as its list; write table ${name} ${elem} = 1, 2, 3`);
    this.expect("=", `a table needs its numbers: table ${name} ${elem} = 1, 2, 3`);
    const values = [this.expression()];
    while (this.is(",")) {
      const { line } = this.next();
      if (this.is("const", "var", "table", "fun")) this.fail("the list ends with a comma, but no number follows", line);
      values.push(this.expression());
    }
    this.endOfStatement();
    return { name, elem, values };
  }

  func() {
    if (++this.functions > MOST_FUNCTIONS) this.fail(`a program can have up to ${MOST_FUNCTIONS} functions, and this is one more`);
    this.next();
    const name = this.name("a function");
    this.functionName = name;
    this.expect("(", `write the parameters in ( ), also if there are none: fun ${name}():`);
    const params = [];
    if (!this.is(")")) {
      do params.push(this.name("a parameter")); while (this.accept(","));
    }
    this.expect(")", `a ) is missing before ${this.found()}`);
    if (params.length > MAX_PARAMETERS) this.fail(`${name} has ${params.length} parameters; ${MAX_PARAMETERS} is the most a function can have`);
    const body = this.block("fun", NO_PARENT);
    this.functionName = null;
    return { name, params, body };
  }

  // ---- statements

  /** Makes the statement that starts at the current token. */
  begin(kind, parent, fn = this.functionName) {
    const { line } = this.token;
    const statement = { kind, id: this.statements.length, fn, line, text: this.textFromHere(), doc: this.docOf(line), parent };
    this.statements.push(statement);
    return statement;
  }

  /** The colon and the indented lines after it. */
  block(word, parent) {
    const { line } = this.token;
    if (this.is("=")) this.fail("to compare two values write ==; a single = gives a variable a value");
    this.expect(":", this.token.kind === "newline"
      ? `a colon is missing at the end of the line`
      : `${this.found()} does not fit here; the line should end with a colon`);
    if (this.token.kind !== "newline") this.fail("put what comes after the colon on the next line, indented");
    this.next();
    if (this.token.kind !== "indent") this.fail(`nothing belongs to this "${word}"; indent the lines that should`, line);
    this.next();
    const body = [];
    while (this.token.kind !== "dedent") body.push(this.statement(parent));
    this.next();
    return body;
  }

  endOfStatement() {
    if (this.token.kind === "newline") return this.next();
    if (this.is("=")) this.fail("to compare two values write ==; a single = gives a variable a value");
    if (this.is(":")) this.fail("this line opens no block, leave out the colon");
    if (this.is("if")) this.fail("an if cannot stand inside a line; write an if and an else block");
    if (this.is(")", "]")) this.fail(`there is a ${this.token.text} too many`);
    return this.fail(`${this.found()} does not fit here; the statement was complete before it`);
  }

  statement(parent) {
    const { kind, text } = this.token;
    if (kind === "indent") this.fail("this line is indented further than the one above, but that one opens no block");
    if (kind === "word") {
      switch (text) {
        case "if": return this.ifStatement(parent);
        case "while": return this.whileStatement(parent);
        case "for": return this.forStatement(parent);
        case "return": return this.returnStatement(parent);
        case "break": case "continue": return this.jumpStatement(parent);
        case "elif": case "else": this.fail(`this "${text}" has no "if" above it with the same indentation`); break;
        case "var": this.fail("var can stand only at the left margin; a local variable just gets a value: x = 0"); break;
        case "const": case "table": case "fun": this.fail(`"${text}" can stand only at the left margin, outside functions`); break;
      }
    }
    if (kind !== "name") this.fail(`a statement cannot start with ${this.found()}`);
    return this.nameStatement(parent);
  }

  /** x = ..., a[i] = ... or f(...) */
  nameStatement(parent) {
    const start = this.at;
    const statement = this.begin("assign", parent);
    const { text: name, line } = this.next();
    if (this.is("(")) {
      this.at = start;
      statement.kind = "call";
      statement.call = this.primary();
    } else {
      statement.name = name;
      if (this.accept("[")) {
        statement.kind = "store";
        statement.index = this.expression();
        this.closeIndex(name);
      }
      if (!this.is("=", "+=", "-=")) this.notAnAssignment(statement);
      statement.op = this.next().text;
      statement.value = this.expression();
    }
    this.endOfStatement();
    return statement;
  }

  notAnAssignment({ kind, name, line }) {
    if (name === "elseif" || name === "elsif") this.fail(`write "elif" instead of "${name}"`, line);
    if (name === "let" || name === "int") this.fail("a local variable just gets a value: x = 0", line);
    if (name === "pass") this.fail("Pane has no pass; leave the block out", line);
    if (this.is("==")) this.fail(`a single = gives ${name} a value; == only compares`);
    if (this.is(",")) this.fail("give a value to one variable at a time, each on a line of its own");
    if (this.is("-") && this.tokens[this.at + 1].text === "-") this.fail("write -= 1 instead of --");
    const isElement = kind === "store", isEnd = this.token.kind === "newline";
    if (isEnd && isElement) this.fail(`this line does nothing; to give an element of ${name} a value write ${name}[0] = 1`);
    if (isEnd) this.fail(`this line does nothing; to give ${name} a value write ${name} = 1, to call it write ${name}()`);
    this.fail(`after "${name}${isElement ? "[...]" : ""}" there should be ${isElement ? "=, += or -=" : "=, +=, -=, [ or ("}, not ${this.found()}`);
  }

  ifStatement(parent) {
    const first = this.begin("if", parent);
    this.condition(first);
    let last = first;
    while (this.is("elif")) {
      last = last.next = this.begin("elif", last.id);
      this.condition(last);
    }
    if (this.is("else")) {
      last = last.next = this.begin("else", last.id);
      this.next();
      if (this.is("if")) this.fail(`write "elif" instead of "else if"`);
      last.body = this.block("else", last.id);
    }
    return first;
  }

  /** The rest of an if, elif or while line, and its block. */
  condition(statement) {
    this.next();
    statement.cond = this.expression();
    statement.body = this.block(statement.kind, statement.id);
    if (statement.kind !== "while") statement.next = null;
  }

  whileStatement(parent) {
    const statement = this.begin("while", parent);
    this.condition(statement);
    return statement;
  }

  forStatement(parent) {
    const statement = this.begin("for", parent);
    const advice = "a for loop looks like this: for i in 0..10:";
    this.next();
    statement.name = this.name("a loop variable");
    this.expect("in", advice);
    statement.from = this.expression();
    this.expect("..", advice);
    statement.to = this.expression();
    statement.body = this.block("for", statement.id);
    return statement;
  }

  returnStatement(parent) {
    const statement = this.begin("return", parent);
    this.next();
    statement.value = this.token.kind === "newline" ? null : this.expression();
    this.endOfStatement();
    return statement;
  }

  jumpStatement(parent) {
    const statement = this.begin(this.token.text, parent);
    this.next();
    this.endOfStatement();
    return statement;
  }

  // ---- expressions, from the weakest operator to the strongest

  expression() {
    if (this.nesting === 0) this.operators = 0;
    if (++this.nesting > DEEPEST_NESTING) this.fail("this expression has too many parts inside parts; work some of them out in lines of their own");
    let left = this.conjunction();
    while (this.is("or")) left = this.binary(left, () => this.conjunction());
    this.nesting--;
    return left;
  }

  /** Steps over an operator and returns it. */
  operator() {
    if (++this.operators > MOST_OPERATORS) this.fail(`this expression has more than ${MOST_OPERATORS} operators; work some parts out in lines of their own`);
    return this.next();
  }

  conjunction() {
    let left = this.negation();
    while (this.is("and")) left = this.binary(left, () => this.negation());
    return left;
  }

  negation() {
    if (!this.is("not")) return this.comparison();
    const { line } = this.operator();
    return { kind: "unary", op: "not", arg: this.negation(), line };
  }

  comparison() {
    let left = this.level(0);
    if (this.is(...COMPARISONS)) {
      left = this.binary(left, () => this.level(0));
      if (this.is(...COMPARISONS)) this.fail("compare two values at a time: write a < b and b < c instead of a < b < c");
    }
    return left;
  }

  level(n) {
    if (n === LEVELS.length) return this.sign();
    let left = this.level(n + 1);
    while (this.is(...LEVELS[n])) left = this.binary(left, () => this.level(n + 1));
    return left;
  }

  binary(left, parseRight) {
    const { text: op, line } = this.operator();
    return { kind: "binary", op, left, right: parseRight(), line };
  }

  sign() {
    if (!this.is("-", "~")) return this.primary();
    const { text: op, line } = this.operator();
    if (op === "-" && this.token.kind === "number" && this.token.value === LARGEST + 1) {
      this.next();
      return { kind: "number", value: -(LARGEST + 1), line };
    }
    return { kind: "unary", op, arg: this.sign(), line };
  }

  primary() {
    const { kind, text, line, value } = this.token;
    if (kind === "number") {
      if (value > LARGEST) this.fail(`${text} is too large; numbers go up to ${LARGEST}`);
      this.next();
      return { kind: "number", value, line };
    }
    if (kind === "name") {
      this.next();
      if (this.accept("(")) return { kind: "call", name: text, args: this.args(), line };
      if (this.accept("[")) {
        const index = this.expression();
        this.closeIndex(text);
        return { kind: "index", name: text, index, line };
      }
      return { kind: "name", name: text, line };
    }
    if (this.accept("(")) {
      const inner = this.expression();
      this.expect(")", `a ) is missing before ${this.found()}`);
      return inner;
    }
    if (this.is("not")) this.fail(`put "not ..." in parentheses here`);
    if (this.is("+")) this.fail("leave out this +, a number without a sign is positive");
    if (kind === "word") this.fail(`"${text}" cannot be used as a value`);
    return this.fail(`a value is missing before ${this.found()}`);
  }

  /** The ] of an index or a size. */
  closeIndex(name) {
    const isSecond = this.is(",") || (this.is("]") && this.tokens[this.at + 1].text === "[");
    if (isSecond) this.fail(`an array has only one index; for rows and columns write ${name}[row * WIDTH + column]`);
    this.expect("]", `a ] is missing before ${this.found()}`);
  }

  args() {
    const args = [];
    if (!this.is(")")) {
      do args.push(this.expression()); while (this.accept(","));
    }
    this.expect(")", `a ) is missing before ${this.found()}`);
    return args;
  }
}

export function parse(source) {
  return new Parser(source).program();
}
