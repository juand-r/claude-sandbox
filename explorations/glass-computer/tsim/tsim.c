/* Engine T: the chip as a network of switches, with time.

   Every transistor is a switch between two nets, worked by a third net, its
   gate. A net is 0, 1 or unknown. When a net changes, the transistors it works
   open or close, and the nets next to them are worked out again:

   - Only conducting transistors are followed. The nets reached this way, up to
     the supplies, are called a group here.
   - A conducting transistor has a strength: 1 weak pull-up, 2 access
     transistor, 3 ordinary. A path is as strong as its weakest transistor. A
     net takes the value of its strongest path to a supply, and a strong signal
     hides weaker ones that would have to pass through its net.
   - If 0 and 1 arrive equally strong the net becomes unknown 1 ps later and the
     fight is reported. Two inputs that switch in the same instant are no fight.
   - A net without a path keeps its value. If somebody relies on it (it works a
     gate, or it has both n and p transistors) this is reported as floating.
   - The new value arrives after the Elmore delay of the path: every resistance
     times all the capacitance that has to be moved through it. If the net is
     worked out again before that and is to stay as it is, the change is dropped.
     If it is worked out again with the same result, the earlier time counts.
   - A net inside a stack of transistors works no gate. Nobody listens to it, so
     its new value counts at once and only the event log shows it with its delay.

   This follows Bryant's switch-level model (strengths, blocked paths) and the
   linear delay model of IRSIM. See README.md for sources and limits.

   Three ways to work out a group give the same result:
     by table    a stage: one output, up to 3 inner nets, up to 4 inputs. The
                 answer for every combination of inputs is worked out once with
                 the general method and remembered.
     by masks    shared lines (memory columns, row lines, register file). Every
                 net keeps counts and masks of its conducting transistors.
     from zero   the reference: looks at every transistor again. Used to build
                 the tables, when a net is unknown, and in the tests.

   No library, no allocation: the caller hands over one block of memory. All
   arithmetic is in whole numbers, so every machine gets the same events. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef int i32;

#define API __attribute__((visibility("default")))
#define GND 0u
#define VDD 1u

enum { LOW, HIGH, UNKNOWN, NOTHING };        /* NOTHING: no path, or no change on its way */

/* ---- process ----------------------------------------------------------- */

/* Ohms of a transistor as long as it is wide, by type (n, p) and by the value
   it passes. It is the time a transistor needs to move a capacitor through half
   of the 2.5 V supply, divided by the capacitance. Worked out by process.py. */
static const u32 OHMS[2][2] = {{8840, 19960}, {58920, 21950}};

#define NANO 1000000000u                     /* conductances are kept in nanosiemens */
#define UNITS_PER_FF 16.384f                 /* capacitance unit: 1 ohm * 1 unit = 2^-14 ps */
#define PS_SHIFT 14
#define PAD_DELAY 2000u                      /* pads change this long after the rising edge, in ps */

/* ---- data -------------------------------------------------------------- */

enum { INPUT, STAGE, LINE, INNER, STACK };   /* INNER, STACK: inside a transistor stack */

typedef struct {
  u32 time, next;                            /* when the change on its way arrives, and the next net in the same slot */
  u32 seen;                                  /* last evaluation round that touched this net */
  u32 fan, dfan;                             /* stages and line transistors worked by this net */
  u16 nfan, ndfan;
  u8 val, pend, kind;                        /* INNER: the value is kept by the stage */
  u8 st;                                     /* STAGE: inputs, plus 16 for every unknown one. INNER: number in the stage */
  union {
    struct {
      u32 row;                               /* STAGE: first row of its table. INNER: the stage */
      u32 cap[4];                            /* output, inner nets */
      u32 ids;                               /* STAGE: where the numbers of the inner nets are */
      u8 inner, innerx, nin;                 /* values of the inner nets, bit k = inner net k; unknown ones */
    } s;
    struct {
      u32 c[2];                              /* conducting transistors to gnd and vdd, counted by strength */
      u32 g[2];                              /* and their conductance */
      u32 cap, adj;                          /* neighbours start at adj */
      u32 mask;                              /* which neighbours are connected now */
    } d;
  };
  u8 wide;                                   /* more than 32 neighbours: d.mask is a place in wmask */
  u8 shown;                                  /* inside a stack: value according to the event log */
  u8 fight;                                  /* the unknown value on its way comes from a fight */
} Net;

typedef struct { u32 a, b; u16 ia, ib; u8 cls, kind, p; } Fet;   /* a transistor of a shared line */
enum { TO_GND, TO_VDD, BETWEEN };
typedef struct { u32 net, cls; } Neighbour;
typedef struct { u32 r[2], g[2], count; u8 strength, p; } Class; /* transistors of equal size and type */

typedef struct {                             /* a net of the group being worked out */
  u64 charge;                                /* capacitance to be moved at this net and behind it */
  u32 net;
  u32 g[2];                                  /* conductance straight to gnd and to vdd */
  u32 r, step;                               /* resistance from the supply to here, and of the last step */
  i32 from;                                  /* the net before it on the path, -1 = the supply */
  u8 direct[2], perhaps[2];                  /* strength straight to gnd and vdd; with unknown gates counted in */
  u8 best;                                   /* strength of the strongest path from any supply */
  u8 reach[2];                               /* strength with which 0 and 1 arrive without being hidden */
  u8 value;
} Node;
typedef struct { u32 a, b, g[2], r[2]; u8 s, perhaps; } Edge;

#define STAGE_FETS 32
#define STAGE_INPUTS 4
#define ROWS (1 << STAGE_INPUTS)
#define MAX_TYPES 512
#define ALWAYS STAGE_INPUTS                  /* "input" of a transistor that always conducts */
typedef struct { u32 hash, shape, n, sig[STAGE_FETS]; } Type;
typedef struct { u32 r[4]; u8 val, drv, bad, unused[13]; } Row;     /* r[k]: resistance shared with node k. 32 bytes, for speed */

static u32 nn, nt;                           /* nets, transistors */
static const u8 *ftype, *fstrength;
static const u32 *fgate, *fsource, *fdrain;
static const u16 *fwidth, *flength;
static const float *fcap;

static Net *net;
static u8 *flat;                             /* values once more, one byte per net, for reading */
static u32 *cap, *local, *cause;
static u8 *fclass;
static Class class[256];
static u32 nclass;
static u32 *chan_at, *chan;                  /* transistors with source or drain on a net */
static u32 *gated_at, *gated;                /* transistors worked by a net */
static u32 *root, *first, *link;             /* nets connected through transistors, open or not */
static u32 *fan, *fan_tmp, *fan_gate, nfan;  /* stage << STAGE_INPUTS | bit of the input */
static Fet *fet;
static Neighbour *adj;
static u32 *wmask;                           /* wide nets: number connected, number of words, words */
static u32 *inner_id, ninner;
static Type *type;
static u32 ntype;
static Row *row;
static u32 (*row_inner)[4][4];               /* the same resistances for the inner nets */
static Node *node;
static Edge *edge;
static u32 nodes, edges;
static u32 *todo;
static u8 *queued;

static u32 now, round_no, event, npend;
static u32 nmaybe;                           /* line transistors with an unknown gate */
static u32 nunknown;                         /* nets with an unknown value */
static u32 last, last_net;                   /* time and net of the last event */
static u32 reference;
static u32 pin[8], want[8];                  /* clk, reset, key 0 to 5 */
static u32 *log_buf, log_cap, log_n;
static u32 *change_buf, change_cap, change_n;

/* What the caller can read after every call. */
enum { LAST_HIGH, LAST_LOW, LAST_HIGH_NET, LAST_LOW_NET, EVENTS, LATE_HIGH, LATE_LOW, CYCLES,
       FIGHTS, FLOATS, UNSTABLE, LONG_DELAYS, LOG_LOST,
       FIRST_KIND, FIRST_NET, FIRST_CYCLE, FIRST_TIME, GUESSED, MOVED, STAGES, LINES, TYPES, INFO_WORDS };
static u32 info[INFO_WORDS];
static u32 cycle_start;

enum { OK, BAD_FORMAT, BAD_NET, BAD_TRANSISTOR, SHORT_CIRCUIT, NO_ROOM, TOO_MANY };

static u32 min(u32 a, u32 b) { return a < b ? a : b; }
static u32 per_nano(u32 g) { return NANO / g; }
static u32 level(u32 c) { return c >> 20 ? 3 : c >> 10 ? 2 : c != 0; }   /* strongest of a packed count */

static void report(u32 kind, u32 n) {
  if (!info[FIGHTS] && !info[FLOATS] && !info[UNSTABLE] && !info[LONG_DELAYS]) {
    info[FIRST_KIND] = kind; info[FIRST_NET] = n;
    info[FIRST_CYCLE] = info[CYCLES]; info[FIRST_TIME] = now - cycle_start;
  }
  info[kind]++;
}

/* ---- queue ------------------------------------------------------------- */

/* A ring with one slot for every picosecond. A slot holds the nets that change in it,
   as a list. A net has at most one change on its way, so the list goes through the
   nets themselves. */
#define SLOTS (1u << 18)
#define MAX_DELAY (SLOTS - 2)
static u32 slot[SLOTS];                      /* the net added last, 0 = none */
static u64 filled[SLOTS / 64];               /* one bit for every slot that is not empty */
static u32 *batch;                           /* the nets that change now, taken out of the ring */
static u32 delivering;                       /* 1 while this is going on */

static void clear_queue(void) {
  for (u32 s = 0; s < SLOTS; s++) slot[s] = 0;
  for (u32 w = 0; w < SLOTS / 64; w++) filled[w] = 0;
  npend = 0;
}

static inline void enqueue(u32 n, u32 t) {
  u32 s = t & (SLOTS - 1);
  net[n].time = t; net[n].next = slot[s];
  slot[s] = n;
  filled[s >> 6] |= 1ull << (s & 63);
  npend++;
}

/* Only 3 of 100 changes are taken back, so nothing is kept ready for finding them. */
static void unlink(u32 n) {
  u32 s = net[n].time & (SLOTS - 1), *at = &slot[s];
  npend--;
  if (delivering && net[n].time == now) return;        /* it is in batch[]; run() passes over it */
  while (*at != n) at = &net[*at].next;
  *at = net[n].next;
  if (!slot[s]) filled[s >> 6] &= ~(1ull << (s & 63));
}

static inline u32 next_slot(void) {          /* the first one from now on that is not empty; there must be one */
  u32 s = now & (SLOTS - 1), w = s >> 6;
  u64 m = filled[w] & (~0ull << (s & 63));
  while (!m) { w = (w + 1) & (SLOTS / 64 - 1); m = filled[w]; }
  return (w << 6) + (u32)__builtin_ctzll(m);
}

/* Empties a slot into the end of batch[] and returns where it begins there. The order is
   that of the net numbers: it must not depend on the order in which changes were found. */
static u32 *take_slot(u32 s) {
  u32 *b = batch + nn;
  for (u32 n = slot[s]; n; n = net[n].next) *--b = n;        /* oldest first, which is nearly right already */
  slot[s] = 0; filled[s >> 6] &= ~(1ull << (s & 63));
  u32 count = (u32)(batch + nn - b);
  for (u32 gap = count > 64 ? count / 3 : 1; gap; gap = gap > 3 ? gap / 3 : gap > 1)      /* insertion sort; long lists first in wide steps */
    for (u32 i = gap; i < count; i++) {
      u32 n = b[i], j = i;
      for (; j >= gap && b[j - gap] > n; j -= gap) b[j] = b[j - gap];
      b[j] = n;
    }
  return b;
}

static inline u32 to_ps(u64 rc) {
  u64 t = (rc + (1u << (PS_SHIFT - 1))) >> PS_SHIFT;
  return t < 1 ? 1 : t > 0xFFFFFFFFu ? 0xFFFFFFFFu : (u32)t;
}

/* ---- values ------------------------------------------------------------ */

static u32 value(u32 n) {
  const Net *p = &net[n];
  if (p->kind != INNER) return p->val;
  const Net *o = &net[p->s.row];
  return (o->s.innerx >> p->st) & 1 ? UNKNOWN : (o->s.inner >> p->st) & 1;
}

static inline void schedule(u32 n, u32 v, u32 delay) {
  if (delay > MAX_DELAY) { report(LONG_DELAYS, n); delay = MAX_DELAY; }
  net[n].pend = (u8)v;
  if (log_buf) cause[n] = event;
  enqueue(n, now + delay);
}

static void drop(u32 n) { unlink(n); net[n].pend = NOTHING; }

/* The log shows a net inside a stack with its delay, although its value already counts. */
static void show(u32 n, u32 v, u32 delay) {
  Net *p = &net[n];
  if (p->pend != NOTHING) drop(n);
  if (p->shown != v) schedule(n, v, delay);
}

static void change(u32 n, u32 v, u32 delay) {
  Net *p = &net[n];
  if (p->kind >= INNER) nunknown += (v == UNKNOWN) - (value(n) == UNKNOWN);
  if (p->kind == INNER) {
    Net *o = &net[p->s.row];
    u8 bit = (u8)(1u << p->st);
    o->s.inner = (u8)(v == HIGH ? o->s.inner | bit : o->s.inner & ~bit);
    o->s.innerx = (u8)(v == UNKNOWN ? o->s.innerx | bit : o->s.innerx & ~bit);
    if (log_buf) show(n, v, delay);
  } else if (p->kind == STACK) {
    p->val = flat[n] = (u8)v;
    if (log_buf) show(n, v, delay);
  } else {
    if (p->pend != NOTHING) {
      if (p->pend == v && (i32)(now + delay - p->time) >= 0) return;
      unlink(n);
    }
    p->fight = 0;
    schedule(n, v, delay);
  }
}

static void stay(u32 n) {                    /* the net keeps the value it has */
  Net *p = &net[n];
  if (p->kind <= LINE && p->pend != NOTHING) drop(n);
}

static void unknown(u32 n, u32 fight) {
  if (value(n) == UNKNOWN) stay(n);
  else { change(n, UNKNOWN, 1); net[n].fight = (u8)fight; }
}

/* ---- the general method ------------------------------------------------ */

static u32 add_node(u32 n) {
  Node *x = &node[nodes];
  x->net = n; x->g[0] = x->g[1] = 0;
  x->direct[0] = x->direct[1] = x->perhaps[0] = x->perhaps[1] = 0;
  local[n] = nodes;
  return nodes++;
}

static void add_direct(u32 i, u32 supply, const Class *c, u32 perhaps) {
  Node *x = &node[i];
  if (c->strength > x->perhaps[supply]) x->perhaps[supply] = c->strength;
  if (perhaps) return;
  if (c->strength > x->direct[supply]) x->direct[supply] = c->strength;
  x->g[supply] += c->g[supply];
}

static void add_edge(u32 a, u32 b, const Class *c, u32 perhaps) {
  for (u32 e = 0; e < edges; e++) {          /* transistors side by side count as one */
    Edge *l = &edge[e];
    if (((l->a == a && l->b == b) || (l->a == b && l->b == a)) && l->perhaps == perhaps) {
      if (c->strength > l->s) l->s = c->strength;
      for (u32 v = 0; v < 2; v++) { l->g[v] += c->g[v]; l->r[v] = per_nano(l->g[v]); }
      return;
    }
  }
  edge[edges++] = (Edge){a, b, {c->g[0], c->g[1]}, {c->r[0], c->r[1]}, c->strength, (u8)perhaps};
}

static u32 raise(u8 *x, u32 v) { if (v <= *x) return 0; *x = (u8)v; return 1; }

static u32 arrive(Node *to, const Node *from, u32 s, u32 v) {
  u32 x = min(from->reach[v], s);
  return x && x >= to->best ? raise(&to->reach[v], x) : 0;
}

static u32 shorter(u32 to, u32 from, const Edge *l) {
  Node *x = &node[to]; const Node *y = &node[from];
  if (y->r == ~0u || min(y->best, l->s) != x->best || y->r + l->r[x->value] >= x->r) return 0;
  x->step = l->r[x->value]; x->r = y->r + x->step; x->from = (i32)from;
  return 1;
}

/* Works out the values and the paths of the nets in node[], joined by edge[]. */
static void solve(void) {
  u32 again, v;
  for (u32 i = 0; i < nodes; i++) {
    Node *x = &node[i];
    x->best = x->direct[0] > x->direct[1] ? x->direct[0] : x->direct[1];
  }
  do {                                       /* strongest certain path, whatever its value */
    again = 0;
    for (u32 e = 0; e < edges; e++) {
      const Edge *l = &edge[e];
      if (l->perhaps) continue;
      again |= raise(&node[l->a].best, min(node[l->b].best, l->s));
      again |= raise(&node[l->b].best, min(node[l->a].best, l->s));
    }
  } while (again);
  for (u32 i = 0; i < nodes; i++) {
    Node *x = &node[i];
    for (v = 0; v < 2; v++) x->reach[v] = x->perhaps[v] >= x->best ? x->perhaps[v] : 0;
  }
  do {                                       /* which values arrive without being hidden */
    again = 0;
    for (u32 e = 0; e < edges; e++) {
      const Edge *l = &edge[e];
      Node *a = &node[l->a], *b = &node[l->b];
      for (v = 0; v < 2; v++) again |= arrive(a, b, l->s, v) | arrive(b, a, l->s, v);
    }
  } while (again);
  for (u32 i = 0; i < nodes; i++) {
    Node *x = &node[i];
    if (!x->reach[0] && !x->reach[1]) x->value = NOTHING;
    else if (x->reach[0] && x->reach[1]) x->value = UNKNOWN;
    else {
      x->value = x->reach[1] ? HIGH : LOW;
      /* A path that only perhaps conducts can confirm the old value, not change it. */
      if (!x->best && value(x->net) != x->value) x->value = UNKNOWN;
    }
    x->r = ~0u; x->from = -1; x->step = 0;
    if (x->value < UNKNOWN && x->best && x->direct[x->value] == x->best) x->r = x->step = per_nano(x->g[x->value]);
  }
  do {                                       /* of the strongest paths, the one of least resistance */
    again = 0;
    for (u32 e = 0; e < edges; e++) {
      const Edge *l = &edge[e];
      if (l->perhaps || node[l->a].value != node[l->b].value || node[l->a].value >= UNKNOWN) continue;
      again |= shorter(l->a, l->b, l) | shorter(l->b, l->a, l);
    }
  } while (again);
}

/* Turns the solution into changes on their way. */
static void apply(u32 certain) {
  for (u32 i = 0; i < nodes; i++) node[i].charge = 0;
  for (u32 i = 0; i < nodes; i++) {
    const Node *x = &node[i];
    if (x->value < UNKNOWN && value(x->net) != x->value)
      for (i32 j = (i32)i; j >= 0; j = node[j].from) node[j].charge += cap[x->net];
  }
  for (u32 i = 0; i < nodes; i++) {
    const Node *x = &node[i];
    u32 n = x->net;
    if (x->value == NOTHING) {
      if (net[n].kind <= LINE) report(FLOATS, n);
      stay(n);
    } else if (x->value == UNKNOWN) unknown(n, certain);
    else if (value(n) == x->value) stay(n);
    else {
      u64 rc = 0;
      for (i32 j = (i32)i; j >= 0; j = node[j].from) rc += node[j].step * node[j].charge;
      change(n, x->value, to_ps(rc));
    }
  }
}

/* Collects the group of net n by looking at every transistor. Returns 1 if all
   transistors met were certainly on or certainly off. */
static u32 gather(u32 n) {
  u32 certain = 1;
  nodes = edges = 0;
  net[n].seen = round_no; add_node(n);
  for (u32 i = 0; i < nodes; i++) {
    u32 u = node[i].net;
    for (u32 k = chan_at[u]; k < chan_at[u + 1]; k++) {
      u32 f = chan[k], x = flat[fgate[f]], perhaps = x == UNKNOWN;
      if (!perhaps && !(x ^ ftype[f])) continue;
      if (perhaps) certain = 0;
      u32 o = fsource[f] == u ? fdrain[f] : fsource[f];
      const Class *c = &class[fclass[f]];
      if (o <= VDD) { add_direct(i, o, c, perhaps); continue; }
      if (net[o].seen != round_no) { net[o].seen = round_no; add_node(o); }
      if (local[o] > i) add_edge(i, local[o], c, perhaps);
    }
  }
  return certain;
}

static void work_out(u32 n) {
  u32 certain = gather(n);
  solve();
  apply(certain);
}

/* ---- stages: by table --------------------------------------------------- */

static void stage_from_zero(u32 o) {
  work_out(o);
  for (u32 k = 0; k < net[o].s.nin; k++) {
    u32 i = inner_id[net[o].s.ids + k];
    if (net[i].seen != round_no) work_out(i);
  }
}

static void show_inner(u32 o, const Row *r, u32 move, u32 out_moves) {
  const Net *p = &net[o];
  u32 (*rr)[4] = row_inner[r - row];
  for (u32 k = 1; k < 4; k++) {
    if (!((move >> k) & 1)) continue;
    u64 rc = out_moves ? (u64)rr[k][0] * p->s.cap[0] : 0;
    for (u32 j = 1; j < 4; j++) if ((move >> j) & 1) rc += (u64)rr[k][j] * p->s.cap[j];
    show(inner_id[p->s.ids + k - 1], (r->val >> k) & 1, to_ps(rc));
  }
}

static inline void eval_stage(u32 o, Net *p) {
  const Row *r = &row[p->s.row + (p->st & (ROWS - 1))];
  if ((p->st >= ROWS) | r->bad | p->s.innerx) { stage_from_zero(o); return; }
  u32 v = r->val & 1, move = (p->s.inner ^ r->val) & r->drv, out_moves = v != p->val;
  if (out_moves) {
    u64 rc = (u64)r->r[0] * p->s.cap[0];
    /* no ifs here: the processor could not guess them */
    for (u32 k = 1; k < 4; k++) rc += (u64)(r->r[k] & (0u - ((move >> k) & 1))) * p->s.cap[k];
    if (p->pend == NOTHING) schedule(o, v, to_ps(rc));
    else change(o, v, to_ps(rc));
  } else if (p->pend != NOTHING) drop(o);
  p->s.inner ^= (u8)move;
  if (log_buf && move) show_inner(o, r, move, out_moves);
}

/* ---- shared lines: by masks --------------------------------------------- */

static void connect(Net *a, u32 i, u32 on) {
  if (!a->wide) a->d.mask ^= 1u << i;
  else {
    u32 *w = wmask + a->d.mask;
    w[2 + (i >> 5)] ^= 1u << (i & 31);
    w[0] += on ? 1 : ~0u;
  }
}

static void toggle(const Fet *t, u32 on) {
  Net *a = &net[t->a];
  const Class *c = &class[t->cls];
  if (t->kind != BETWEEN) {
    if (on) { a->d.c[t->kind] += c->count; a->d.g[t->kind] += c->g[t->kind]; }
    else    { a->d.c[t->kind] -= c->count; a->d.g[t->kind] -= c->g[t->kind]; }
  } else { connect(a, t->ia, on); connect(&net[t->b], t->ib, on); }
}

static inline int connected(const Net *p) { return p->wide ? wmask[p->d.mask] != 0 : p->d.mask != 0; }

static void line_alone(u32 n, Net *p) {
  u32 a = level(p->d.c[0]), b = level(p->d.c[1]), v = a > b ? LOW : HIGH;
  if (a == b) {
    if (a) unknown(n, 1);
    else { if (p->kind == LINE) report(FLOATS, n); stay(n); }
  } else if (p->val == v) stay(n);
  else change(n, v, to_ps((u64)per_nano(p->d.g[v]) * p->d.cap));
}

static void line_group(u32 n) {
  u32 sides = 0, work = 0, high = 0;
  nodes = edges = 0;
  net[n].seen = round_no; add_node(n);
  for (u32 i = 0; i < nodes; i++) {
    Node *x = &node[i];
    const Net *p = &net[x->net];
    for (u32 v = 0; v < 2; v++) {
      x->direct[v] = x->perhaps[v] = (u8)level(p->d.c[v]);
      x->g[v] = p->d.g[v];
      if (p->d.c[v]) sides |= 1u << v;
    }
    work |= p->pend != NOTHING && p->kind == LINE;
    high |= 1u << p->val;
    const u32 *w = p->wide ? wmask + p->d.mask + 2 : &p->d.mask;
    u32 words = p->wide ? w[-1] : 1;
    for (u32 k = 0; k < words; k++)
      for (u32 m = w[k]; m; m &= m - 1) {
        const Neighbour *o = &adj[p->d.adj + k * 32 + (u32)__builtin_ctz(m)];
        if (net[o->net].seen != round_no) { net[o->net].seen = round_no; add_node(o->net); }
        if (local[o->net] > i) add_edge(i, local[o->net], &class[o->cls], 0);
      }
  }
  if (!work && ((sides == 1 && high == 1u << LOW) || (sides == 2 && high == 1u << HIGH))) return;
  solve();
  apply(1);
}

static void eval_line(u32 n) {
  Net *p = &net[n];
  if (p->seen == round_no) return;
  if (nmaybe | reference) { work_out(n); return; }
  if (connected(p)) line_group(n);
  else { p->seen = round_no; line_alone(n, p); }
}

/* ---- events ------------------------------------------------------------- */

static void next_round(void) {
  if (++round_no) return;
  for (u32 n = 0; n < nn; n++) net[n].seen = 0;
  round_no = 1;
}

/* Most of the work in the memories is one more or one less pull-down on a row line
   that is low anyway. Nothing needs to be worked out then. */
static inline int stays_low(const Net *p) {
  return p->val == LOW && p->pend == NOTHING && !connected(p) && level(p->d.c[0]) > level(p->d.c[1]);
}

/* A net has changed from one known value to another. All transistors it works
   switch at once; only then are the lines worked out. */
static void switch_lines(const Net *p, u32 v) {
  u32 n = 0, all = nmaybe | reference;
  for (const Fet *t = fet + p->dfan, *end = t + p->ndfan; t < end; t++) {
    toggle(t, v ^ t->p);
    if (t->kind == BETWEEN) { todo[n++] = t->a; todo[n++] = t->b; }
    else if (all || !stays_low(&net[t->a])) todo[n++] = t->a;
  }
  for (u32 i = 0; i < n; i++) eval_line(todo[i]);
}

static void switch_stages(const Net *p) {
  for (const u32 *f = fan + p->fan, *end = f + p->nfan; f < end; f++) {
    u32 o = *f >> STAGE_INPUTS;
    net[o].st ^= *f & (ROWS - 1);
    eval_stage(o, &net[o]);
  }
}

/* The same if the net is or was unknown. */
static void switch_unknown(const Net *p, u32 old, u32 v) {
  u32 n = 0;
  for (const u32 *f = fan + p->fan, *end = f + p->nfan; f < end; f++) {
    u32 o = *f >> STAGE_INPUTS, bit = *f & (ROWS - 1);
    net[o].st = (u8)((net[o].st & ~bit) + (v == HIGH ? bit : 0) + (v == UNKNOWN ? ROWS : 0) - (old == UNKNOWN ? ROWS : 0));
    eval_stage(o, &net[o]);
  }
  for (const Fet *t = fet + p->dfan, *end = t + p->ndfan; t < end; t++) {
    u32 was = old < UNKNOWN && (old ^ t->p), is = v < UNKNOWN && (v ^ t->p);
    if (was != is) toggle(t, is);
    nmaybe += (v == UNKNOWN) - (old == UNKNOWN);
    todo[n++] = t->a;
    if (t->kind == BETWEEN) todo[n++] = t->b;
  }
  for (u32 i = 0; i < n; i++) eval_line(todo[i]);
}

static inline void fire(u32 n, Net *p, u32 v) {
  u32 old = p->val;
  p->val = flat[n] = (u8)v;
  if (change_buf) { if (change_n < change_cap) change_buf[change_n] = n; change_n++; }
  next_round();
  if ((old | v) < UNKNOWN) {
    switch_stages(p);
    if (p->ndfan) switch_lines(p, v);
  } else {
    nunknown += (v == UNKNOWN) - (old == UNKNOWN);
    if (v == UNKNOWN && p->kind != INPUT && p->fight) report(FIGHTS, n);
    switch_unknown(p, old, v);
  }
}

static void note(u32 n, u32 v) {             /* writes the event into the log */
  if (log_n == log_cap) { info[LOG_LOST]++; return; }
  u32 *e = log_buf + 3 * log_n++;
  e[0] = now - cycle_start; e[1] = n | v << 30; e[2] = cause[n];
}

#define NO_CAUSE 0xFFFFFFFFu
#define RUNAWAY 20000000u                    /* this many events in one go: the netlist oscillates */
#define SETTLE_LIMIT 10000000u               /* ps allowed for settling after the state is set */

/* Runs until nothing is on its way, or up to the given time. */
static void run(u32 end) {
  u32 limit = info[EVENTS] + RUNAWAY;
  while (npend) {
    u32 s = next_slot(), t = now + ((s - now) & (SLOTS - 1));
    if ((i32)(t - end) >= 0) break;
    if (info[EVENTS] >= limit) { report(UNSTABLE, slot[s]); break; }
    now = t;
    delivering = 1;
    for (const u32 *b = take_slot(s), *stop = batch + nn; b < stop; b++) {
      u32 n = *b;
      Net *p = &net[n];
      u32 v = p->pend;
      if (v == NOTHING || p->time != now) continue;    /* another change of this moment has dropped it or put it off */
      p->pend = NOTHING; npend--;
      if (log_buf) { event = log_n; note(n, v); }
      if (p->kind >= INNER) { p->shown = (u8)v; continue; }
      info[EVENTS]++;
      last = now; last_net = n;
      fire(n, p, v);
    }
    delivering = 0;
  }
}

static void start(void) {                    /* time and event log start here */
  cycle_start = last = now;
  last_net = log_n = event = info[EVENTS] = 0;
}

static void set_input(u32 n, u32 v, u32 delay) {
  Net *p = &net[n];
  if (p->pend != NOTHING) drop(n);
  if (p->val == v) return;
  u32 keep = event;
  event = NO_CAUSE;
  schedule(n, v, delay);
  event = keep;
}

/* ---- loading ------------------------------------------------------------ */

static u64 arena;
static void *take(u64 bytes) {
  u64 at = arena;
  arena += (bytes + 63) & ~63ull;
  return (void *)(unsigned long)at;
}

static int open_file(const u8 *file) {
  const u32 *h = (const u32 *)file;
  if (h[0] != 0x54454E31 || h[1] != 1 || h[2] < 2 || h[2] >> (32 - STAGE_INPUTS)) return BAD_FORMAT;
  nn = h[2]; nt = h[3];
  ftype = file + 16; fstrength = ftype + nt;
  const u8 *at = file + ((16 + 2ull * nt + 3) & ~3ull);
  fgate = (const u32 *)at; fsource = fgate + nt; fdrain = fsource + nt;
  fwidth = (const u16 *)(fdrain + nt); flength = fwidth + nt;
  fcap = (const float *)(flength + nt);
  return OK;
}

static int counts(u32 f) { return fsource[f] != fdrain[f]; }     /* a transistor with both ends on one net does nothing */
static u32 end_a(u32 f) { return fsource[f] > VDD ? fsource[f] : fdrain[f]; }
static u32 end_b(u32 f) { return fsource[f] > VDD ? fdrain[f] : fsource[f]; }

/* Every table is as large as it can get for this many nets and transistors. */
static void lay_out(void) {
  u32 ends = 0, between = 0;
  for (u32 f = 0; f < nt; f++) {
    ends += (fsource[f] > VDD) + (fdrain[f] > VDD);
    between += fsource[f] > VDD && fdrain[f] > VDD;
  }
  net = take(sizeof(Net) * (u64)nn);
  flat = take(nn); queued = take(nn); fclass = take(nt);
  cap = take(4ull * nn); local = take(4ull * nn); cause = take(4ull * nn);
  chan_at = take(4ull * (nn + 1)); chan = take(4ull * ends);
  gated_at = take(4ull * (nn + 1)); gated = take(4ull * nt);
  root = take(4ull * nn); first = take(4ull * nn); link = take(4ull * nn);
  fan = take(4ull * nt); fan_tmp = take(4ull * nt); fan_gate = take(4ull * nt);
  fet = take(sizeof(Fet) * (u64)nt);
  adj = take(sizeof(Neighbour) * 2ull * between);
  wmask = take(4ull * between + 64);         /* a wide net has over 32 neighbours and needs 2 + n / 32 + 1 words */
  inner_id = take(4ull * nn);
  type = take(sizeof(Type) * MAX_TYPES);
  row = take(sizeof(Row) * MAX_TYPES * ROWS);
  row_inner = take(sizeof *row_inner * MAX_TYPES * ROWS);
  node = take(sizeof(Node) * (u64)(nn > 4 ? nn : 4)); edge = take(sizeof(Edge) * (u64)(between + STAGE_FETS));
  todo = take(4ull * (nn + 2ull * 0xFFFF));   /* a net works at most 0xFFFF line transistors */
  batch = take(4ull * nn);
}

static u32 find(u32 x) {
  while (root[x] != x) { root[x] = root[root[x]]; x = root[x]; }
  return x;
}

static int find_class(u32 f) {
  u32 r[2], i;
  for (u32 v = 0; v < 2; v++) r[v] = (u32)((u64)OHMS[ftype[f]][v] * flength[f] / fwidth[f]);
  if (!r[0] || !r[1]) return 0;
  for (i = 0; i < nclass; i++)
    if (class[i].p == ftype[f] && class[i].strength == fstrength[f]
        && class[i].g[0] == NANO / r[0] && class[i].g[1] == NANO / r[1]) break;
  if (i == 256) return 0;
  if (i == nclass) {
    Class *c = &class[nclass++];
    c->p = ftype[f]; c->strength = fstrength[f]; c->count = 1u << (10 * (fstrength[f] - 1));
    for (u32 v = 0; v < 2; v++) { c->g[v] = NANO / r[v]; c->r[v] = per_nano(c->g[v]); }
  }
  fclass[f] = (u8)i;
  return 1;
}

static int is_stack(u32 n) {                 /* works no gate, and only one type of transistor touches it */
  if (gated_at[n + 1] != gated_at[n]) return 0;
  for (u32 k = chan_at[n] + 1; k < chan_at[n + 1]; k++) if (ftype[chan[k]] != ftype[chan[k - 1]]) return 0;
  return 1;
}

static u32 shared_step(u32 i, u32 k) {       /* resistance that the paths to nodes i and k have in common */
  u32 r = 0;
  if (node[i].value >= UNKNOWN || node[k].value >= UNKNOWN) return 0;
  for (i32 a = (i32)i; a >= 0; a = node[a].from)
    for (i32 b = (i32)k; b >= 0; b = node[b].from) if (a == b) r += node[a].step;
  return r;
}

static void build_rows(const Type *y, u32 inputs, u32 members) {
  for (u32 st = 0; st < 1u << inputs; st++) {
    Row *w = &row[(y - type) * ROWS + st];
    nodes = edges = 0;
    for (u32 i = 0; i < members; i++) add_node(i);     /* the numbers are not used */
    for (u32 k = 0; k < y->n; k++) {
      u32 in = y->sig[k] >> 16, a = (y->sig[k] >> 4) & 15, b = y->sig[k] & 15;
      const Class *c = &class[(y->sig[k] >> 8) & 255];
      if (in != ALWAYS && !(((st >> in) & 1) ^ c->p)) continue;
      if (b >= 4) add_direct(a, b - 4, c, 0); else add_edge(a, b, c, 0);
    }
    solve();
    *w = (Row){{0}, 0, 0, node[0].value >= UNKNOWN, {0}};
    for (u32 i = 0; i < members; i++) {
      if (node[i].value == UNKNOWN) w->bad = 1;
      if (node[i].value == HIGH) w->val |= (u8)(1u << i);
      if (node[i].value < UNKNOWN && i) w->drv |= (u8)(1u << i);
      w->r[i] = shared_step(0, i);
      for (u32 k = 0; k < 4; k++) row_inner[w - row][i][k] = k < members ? shared_step(i, k) : 0;
    }
  }
}

static u32 place_of(u32 n, u32 *list, u32 *count) {
  for (u32 i = 0; i < *count; i++) if (list[i] == n) return i;
  list[*count] = n;
  return (*count)++;
}

/* Makes a stage of an output and its inner nets. Returns 0 if they do not fit in a table. */
static int make_stage(u32 out, const u32 *inner, u32 nin) {
  u32 f[STAGE_FETS], n = 0, in[STAGE_INPUTS + 1], ni = 0, member[4] = {out}, nm = 1;
  Type y = {2166136261u, 0, 0, {0}};
  for (u32 m = 0; m <= nin; m++) {
    u32 who = m ? inner[m - 1] : out;
    for (u32 k = chan_at[who]; k < chan_at[who + 1]; k++) {
      u32 x = chan[k], j = n;
      if (end_a(x) != who) continue;
      if (n == STAGE_FETS) return 0;
      for (; j && f[j - 1] > x; j--) f[j] = f[j - 1];
      f[j] = x; n++;
    }
  }
  /* Inputs and inner nets are numbered in the order of the transistors in the
     file, so that equal gates give equal types. */
  for (u32 k = 0; k < n; k++) {
    u32 g = fgate[f[k]], i = ALWAYS, a, b;
    if (g == out) return 0;
    if (g <= VDD) { if (!(g ^ ftype[f[k]])) continue; }
    else { i = place_of(g, in, &ni); if (ni > STAGE_INPUTS) return 0; }
    a = place_of(end_a(f[k]), member, &nm);
    b = end_b(f[k]) <= VDD ? 4 + end_b(f[k]) : place_of(end_b(f[k]), member, &nm);
    u32 s = i << 16 | (u32)fclass[f[k]] << 8 | (a < b ? a << 4 | b : b << 4 | a), j = y.n++;
    for (; j && y.sig[j - 1] > s; j--) y.sig[j] = y.sig[j - 1];
    y.sig[j] = s;
  }
  y.shape = ni << 4 | (nin + 1);
  if (nm != nin + 1) return 0;               /* an inner net that only touches transistors that never conduct */
  for (u32 k = 0; k < y.n; k++) y.hash = (y.hash ^ y.sig[k]) * 16777619u;
  u32 t = 0;
  for (; t < ntype; t++) {
    if (type[t].hash != y.hash || type[t].shape != y.shape || type[t].n != y.n) continue;
    u32 k = 0;
    while (k < y.n && type[t].sig[k] == y.sig[k]) k++;
    if (k == y.n) break;
  }
  if (t == ntype) {
    if (ntype == MAX_TYPES) return 0;
    type[ntype++] = y;
    build_rows(&type[t], ni, nm);
  }
  Net *p = &net[out];
  p->kind = STAGE; p->s.row = t * ROWS; p->s.ids = ninner; p->s.nin = (u8)nin;
  for (u32 k = 0; k < 4; k++) p->s.cap[k] = k < nm ? cap[member[k]] : 0;
  for (u32 k = 1; k < nm; k++) {
    Net *q = &net[member[k]];
    q->kind = INNER; q->s.row = out; q->st = (u8)k;
    inner_id[ninner++] = member[k];
  }
  for (u32 k = 0; k < ni; k++) { fan_gate[nfan] = in[k]; fan_tmp[nfan++] = out << STAGE_INPUTS | 1u << k; }
  return 1;
}

static void sort_by_net(u32 *at, u32 total_nets) {     /* turns counts into starting places */
  u32 sum = 0;
  for (u32 n = 0; n <= total_nets; n++) { u32 c = at[n]; at[n] = sum; sum += c; }
}

static int build(void) {
  for (u32 n = 0; n < nn; n++) {
    float c = fcap[n] * UNITS_PER_FF + 0.5f;
    if (!(c >= 0 && c < 1e9f)) return BAD_NET;
    cap[n] = c < 1 ? 1 : (u32)c;
    net[n] = (Net){0};
    net[n].pend = NOTHING;
    chan_at[n] = gated_at[n] = 0;
    root[n] = n; first[n] = link[n] = 0; local[n] = 0;
  }
  chan_at[nn] = gated_at[nn] = 0;
  nclass = ntype = ninner = nfan = 0;

  for (u32 f = 0; f < nt; f++) {
    if (fgate[f] >= nn || fsource[f] >= nn || fdrain[f] >= nn) return BAD_NET;
    if (ftype[f] > 1 || fstrength[f] < 1 || fstrength[f] > 3 || !fwidth[f] || !find_class(f)) return BAD_TRANSISTOR;
    if (!counts(f)) continue;
    if (fsource[f] <= VDD && fdrain[f] <= VDD) return SHORT_CIRCUIT;
    if (fsource[f] > VDD) chan_at[fsource[f]]++;
    if (fdrain[f] > VDD) chan_at[fdrain[f]]++;
    gated_at[fgate[f]]++;
    if (fsource[f] > VDD && fdrain[f] > VDD) root[find(fsource[f])] = find(fdrain[f]);
  }
  sort_by_net(chan_at, nn); sort_by_net(gated_at, nn);
  for (u32 f = 0; f < nt; f++) {
    if (!counts(f)) continue;
    if (fsource[f] > VDD) chan[chan_at[fsource[f]]++] = f;
    if (fdrain[f] > VDD) chan[chan_at[fdrain[f]]++] = f;
    gated[gated_at[fgate[f]]++] = f;
  }
  for (u32 n = nn; n > 0; n--) { chan_at[n] = chan_at[n - 1]; gated_at[n] = gated_at[n - 1]; }
  chan_at[0] = gated_at[0] = 0;

  /* Nets joined by transistors, whether these conduct or not. Those that fit become stages. */
  info[STAGES] = info[LINES] = 0;
  for (u32 n = nn - 1; n > VDD; n--) {
    if (chan_at[n + 1] == chan_at[n]) continue;        /* nothing drives it from inside: INPUT */
    u32 r = find(n);
    link[n] = first[r]; first[r] = n;
  }
  for (u32 r = 2; r < nn; r++) {
    u32 out = 0, nout = 0, inner[3], nin = 0;
    if (!first[r]) continue;
    for (u32 n = first[r]; n; n = link[n]) {
      if (!is_stack(n)) { out = n; nout++; }
      else { if (nin < 3) inner[nin] = n; nin++; }
    }
    if (nout == 1 && nin <= 3 && make_stage(out, inner, nin)) { info[STAGES]++; continue; }
    for (u32 n = first[r]; n; n = link[n]) { net[n].kind = is_stack(n) ? STACK : LINE; info[LINES]++; }
  }
  info[TYPES] = ntype;

  /* Which stages a net works. */
  for (u32 k = 0; k < nfan; k++) {
    if (net[fan_gate[k]].nfan == 0xFFFF) return TOO_MANY;
    net[fan_gate[k]].nfan++;
  }
  for (u32 n = 0, at = 0; n < nn; n++) { net[n].fan = at; at += net[n].nfan; net[n].nfan = 0; }
  for (u32 k = 0; k < nfan; k++) { Net *p = &net[fan_gate[k]]; fan[p->fan + p->nfan++] = fan_tmp[k]; }

  /* Neighbours of the shared lines, then their transistors in the order of their gates. */
  u32 at = 0, words = 0;
  for (u32 n = 2; n < nn; n++) {
    if (net[n].kind != LINE && net[n].kind != STACK) continue;
    u32 k = 0, direct[2][4] = {{0}};
    for (u32 i = chan_at[n]; i < chan_at[n + 1]; i++) {
      u32 f = chan[i];
      if (fsource[f] > VDD && fdrain[f] > VDD) k++;
      else if (++direct[end_b(f)][fstrength[f]] > 1023) return TOO_MANY;      /* see level() */
    }
    if (k > 0xFFFF) return TOO_MANY;
    net[n].d.cap = cap[n]; net[n].d.adj = at; at += k;
    net[n].wide = k > 32;
    if (k > 32) { net[n].d.mask = words; wmask[words + 1] = (k + 31) / 32; words += 2 + (k + 31) / 32; }
    local[n] = 0;                            /* neighbours entered so far */
  }
  at = 0;
  for (u32 g = 0; g < nn; g++) {
    net[g].dfan = at;
    for (u32 i = gated_at[g]; i < gated_at[g + 1]; i++) {
      u32 f = gated[i], a = end_a(f), b = end_b(f);
      if (net[a].kind != LINE && net[a].kind != STACK) continue;
      Fet *t = &fet[at++];
      *t = (Fet){a, b, 0, 0, fclass[f], b == GND ? TO_GND : b == VDD ? TO_VDD : BETWEEN, ftype[f]};
      if (b > VDD) {
        t->ia = (u16)local[a]++; t->ib = (u16)local[b]++;
        adj[net[a].d.adj + t->ia] = (Neighbour){b, fclass[f]};
        adj[net[b].d.adj + t->ib] = (Neighbour){a, fclass[f]};
      }
    }
    if (at - net[g].dfan > 0xFFFF) return TOO_MANY;
    net[g].ndfan = (u16)(at - net[g].dfan);
  }
  return OK;
}

/* ---- state -------------------------------------------------------------- */

static u32 todo_in, todo_out;
static void ask(u32 n) {                     /* puts an unknown net on the list, once */
  if (n <= VDD || flat[n] != UNKNOWN || queued[n]) return;
  queued[n] = 1; todo[todo_in] = n;
  if (++todo_in == nn) todo_in = 0;
}

static void ask_neighbours(u32 n) {
  for (u32 i = gated_at[n]; i < gated_at[n + 1]; i++) { ask(fsource[gated[i]]); ask(fdrain[gated[i]]); }
}

/* Works out the nets the caller did not give. Known nets are never touched here.
   Returns how many had to be guessed, because nothing determines them. */
static u32 resolve(void) {
  u32 guessed = 0, scan = 2;
  todo_in = todo_out = 0;
  for (u32 n = 0; n < nn; n++) queued[n] = 0;
  for (u32 n = 2; n < nn; n++) ask(n);
  for (;;) {
    while (todo_in != todo_out) {
      u32 n = todo[todo_out];
      queued[n] = 0;
      if (++todo_out == nn) todo_out = 0;
      if (flat[n] != UNKNOWN || net[n].kind == INPUT) continue;
      next_round();
      gather(n); solve();
      for (u32 i = 0; i < nodes; i++) {
        u32 m = node[i].net;
        if (flat[m] != UNKNOWN || node[i].value >= UNKNOWN || !node[i].best) continue;
        flat[m] = node[i].value;
        ask_neighbours(m);
      }
    }
    while (scan < nn && flat[scan] != UNKNOWN) scan++;
    if (scan == nn) return guessed;
    flat[scan] = LOW;                        /* a net inside a stack may well be cut off: no guess */
    if (net[scan].kind < INNER) guessed++;
    ask_neighbours(scan);
  }
}

/* Counts, masks and stage inputs from the values in flat[]. */
static void rebuild(void) {
  nmaybe = nunknown = 0;
  for (u32 n = 0; n < nn; n++) {
    Net *p = &net[n];
    p->pend = NOTHING; p->shown = flat[n];
    nunknown += flat[n] == UNKNOWN;
    if (p->kind == INNER) continue;
    p->val = flat[n];
    if (p->kind == STAGE) {
      p->st = p->s.inner = p->s.innerx = 0;
      for (u32 k = 0; k < p->s.nin; k++) {
        u32 v = flat[inner_id[p->s.ids + k]];
        p->s.inner |= (u8)((v == HIGH) << (k + 1)); p->s.innerx |= (u8)((v == UNKNOWN) << (k + 1));
      }
    } else if (p->kind == LINE || p->kind == STACK) {
      p->d.c[0] = p->d.c[1] = p->d.g[0] = p->d.g[1] = 0;
      if (!p->wide) p->d.mask = 0;
      else { u32 *w = wmask + p->d.mask; w[0] = 0; for (u32 k = 0; k < w[1]; k++) w[2 + k] = 0; }
    }
  }
  for (u32 g = 0; g < nn; g++) {
    const Net *p = &net[g];
    u32 v = flat[g];
    for (u32 k = p->fan; k < p->fan + p->nfan; k++)
      net[fan[k] >> STAGE_INPUTS].st += (u8)(v == HIGH ? fan[k] & (ROWS - 1) : v == UNKNOWN ? ROWS : 0);
    for (u32 k = p->dfan; k < p->dfan + p->ndfan; k++) {
      if (v == UNKNOWN) nmaybe++;
      else if (v ^ fet[k].p) toggle(&fet[k], 1);
    }
  }
}

/* ---- interface ---------------------------------------------------------- */

/* Bytes of work memory needed for a netlist file, 0 if it is not one. Forgets
   whatever was loaded before. */
API u32 t_size(const u8 *file) {
  if (open_file(file)) return 0;
  arena = 0;
  lay_out();
  return arena < 0xFFFFFFFFu ? (u32)arena + 64 : 0;
}

/* Builds everything. The file must stay where it is. 0 = done, else one of the error numbers. */
API u32 t_load(const u8 *file, u8 *memory, u32 size) {
  u32 need = t_size(file);
  if (!need) return BAD_FORMAT;
  if (size < need) return NO_ROOM;
  arena = ((u64)(unsigned long)memory + 63) & ~63ull;
  lay_out();
  for (u32 i = 0; i < INFO_WORDS; i++) info[i] = 0;
  for (u32 i = 0; i < 8; i++) pin[i] = want[i] = 0;
  log_buf = change_buf = 0; reference = 0; round_no = 0; now = 0;
  clear_queue();
  return (u32)build();
}

/* Tells which nets are the clock, reset and the six key pads. 0 = done. */
API u32 t_pins(const u32 *ids) {
  for (u32 i = 0; i < 8; i++) {
    if (ids[i] >= nn || net[ids[i]].kind != INPUT) return BAD_NET;
    pin[i] = ids[i];
  }
  return OK;
}

/* Sets the whole state: one byte per net, 0, 1, or 2 for "work it out". Returns
   the number of nets that had to be guessed plus the number that did not stay
   where they were put. 0 means: complete, and a settled state. */
API u32 t_inject(const u8 *given) {
  u32 *keep_log = log_buf;
  log_buf = 0;
  clear_queue();
  for (u32 i = FIGHTS; i <= GUESSED; i++) info[i] = 0;
  for (u32 n = 0; n < nn; n++) flat[n] = given[n] > HIGH ? UNKNOWN : given[n];
  flat[GND] = LOW; flat[VDD] = HIGH;
  info[GUESSED] = resolve();
  rebuild();
  for (u32 i = 0; i < 8; i++) want[i] = pin[i] ? net[pin[i]].val : 0;
  next_round();
  event = NO_CAUSE;
  cycle_start = now;
  for (u32 n = 2; n < nn; n++) {
    if (net[n].kind == STAGE) eval_stage(n, &net[n]);
    else if (net[n].kind == LINE || net[n].kind == STACK) eval_line(n);
  }
  info[MOVED] = npend;
  run(now + SETTLE_LIMIT);
  if (npend) report(UNSTABLE, slot[next_slot()]);
  log_buf = keep_log;
  for (u32 n = 0; n < nn; n++) net[n].shown = (u8)value(n);
  return info[GUESSED] + info[MOVED];
}

/* Drives a net from outside, at once. Only nets that no transistor drives. */
API u32 t_drive(u32 n, u32 v) {
  if (n <= VDD || n >= nn || net[n].kind != INPUT || v > UNKNOWN) return BAD_NET;
  set_input(n, v, 0);
  return OK;
}

/* Runs until nothing moves, at most `limit` ps. Returns the time of the last event, or ~0 if it did not settle. */
API u32 t_settle(u32 limit) {
  start();
  run(now + limit);
  return npend ? ~0u : last - cycle_start;
}

/* Lets exactly this much time pass, whether things have settled or not. */
API void t_wait(u32 ps) { u32 end = now + ps; run(end); now = end; }

/* Pads as they shall be from the next cycle on. */
API void t_set_reset(u32 on) { want[1] = on & 1; }
API void t_set_keys(u32 bits) { for (u32 i = 0; i < 6; i++) want[2 + i] = (bits >> i) & 1; }

/* One clock cycle, starting with the rising edge. Returns 0, or the number of
   problems found since the state was set (see info). */
API u32 t_cycle(u32 high, u32 low) {
  start();
  for (u32 i = 1; i < 8; i++) if (pin[i] && net[pin[i]].val != want[i]) set_input(pin[i], want[i], PAD_DELAY);
  set_input(pin[0], HIGH, 0);
  u32 fall = now + high, end = fall + low;
  run(fall);
  info[LAST_HIGH] = last - cycle_start; info[LAST_HIGH_NET] = last_net; info[LATE_HIGH] = npend;
  now = last = fall; last_net = 0;
  set_input(pin[0], LOW, 0);
  run(end);
  info[LAST_LOW] = last - fall; info[LAST_LOW_NET] = last_net; info[LATE_LOW] = npend;
  now = end;
  if (nunknown && !info[FIGHTS])             /* a fight that no gate can see, inside a stack */
    for (u32 n = 2; n < nn && !info[FIGHTS]; n++) if (value(n) == UNKNOWN) report(FIGHTS, n);
  info[CYCLES]++;
  return info[FIGHTS] + info[FLOATS] + info[UNSTABLE] + info[LONG_DELAYS] + info[LATE_HIGH] + info[LATE_LOW];
}

/* Runs cycles until n are done or a problem appears. Returns the number done without one. */
API u32 t_run(u32 n, u32 high, u32 low) {
  for (u32 i = 0; i < n; i++) if (t_cycle(high, low)) return i;
  return n;
}

API u32 t_value(u32 n) { return n < nn ? value(n) : UNKNOWN; }

/* All values, one byte per net. The address stays the same and the values stay up
   to date, except for nets inside small transistor stacks: only this call fills them in. */
API const u8 *t_values(void) {
  for (u32 n = 0; n < nn; n++) if (net[n].kind == INNER) flat[n] = (u8)value(n);
  return flat;
}

API const u32 *t_info(void) { return info; }

/* From now on writes the events of every cycle to a buffer of `entries` times three words:
   time in ps since the rising edge, net number + value << 30, number of the event that
   caused it (~0 for the clock and the pads). A null buffer switches it off. */
API void t_log(u32 *buffer, u32 entries) {
  log_buf = entries ? buffer : 0; log_cap = entries; log_n = 0; info[LOG_LOST] = 0;
  for (u32 n = 0; n < nn; n++) { net[n].shown = (u8)value(n); cause[n] = NO_CAUSE; }
}
API u32 t_log_count(void) { return log_n; }

/* From now on writes the number of every net that changes into a list, for a comparison
   that need not look at all nets. A net can be on it more than once; nets inside stacks are
   not. A null list switches it off. */
API void t_list_changes(u32 *list, u32 entries) { change_buf = entries ? list : 0; change_cap = entries; change_n = 0; }

/* How many changes there were since the last call. If they are more than the list has room for, the rest is missing. */
API u32 t_changes(void) { u32 n = change_n; change_n = 0; return n; }

/* For the tests: work everything out from zero instead of using tables and masks. */
API void t_reference(u32 on) {
  reference = on;
  for (u32 r = 0; r < ntype * ROWS; r++) row[r].bad = (u8)((row[r].bad & 1) | (on ? 2 : 0));
}

#ifdef __wasm__
extern u8 __heap_base;
API u8 *t_heap(void) { return &__heap_base; }          /* first free byte of the memory */
#endif
