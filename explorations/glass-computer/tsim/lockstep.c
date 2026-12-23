/* Runs engine T next to engine G and compares every net of T at the settled point
   of every cycle. Prepared and called by lockstep.py.

   All expected values come from engine G: its words, its registers and its RAM.
   They are collected in one array of bits, truth[]. The row and column lines
   inside the memory blocks, which G does not keep, are added to it; they follow
   from the address and the contents. A rule from lockstep.py says for every net
   of T how its value follows from at most four of these bits. In most cases it is
   one of them; for a node inside a cell it is a function of the cell's inputs.

   Not compared are the nets between two transistors of a stack: they work no gate
   and may keep an old charge.

   If all nets agreed after one cycle, only nets that have changed since then, in G or
   in T, can disagree after the next. So most of the time only these are looked at. All
   of them are compared at the start, at the end, now and then in between, and as soon as
   something is wrong. test_t_lockstep.py checks on broken netlists that this finds
   the same as comparing all nets after every cycle. */
#include <stdint.h>
#include <string.h>

#define API __attribute__((visibility("default")))
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;

/* engine G (docs/ARCHITECTURE.md, section 7.3). g_step is g_run without the stop when the machine has halted. */
u32 *g_words(void), *g_rom(void), *g_tables(void), *g_ram(void), *g_regs(void);
void g_step(u32 n);

/* engine T (tsim.c) */
u32 t_inject(const u8 *values), t_cycle(u32 high, u32 low);
const u32 *t_info(void);
const u8 *t_values(void);
void t_list_changes(u32 *list, u32 entries);
u32 t_changes(void);
enum { LAST_HIGH, LAST_LOW, LAST_HIGH_NET, LAST_LOW_NET, EVENTS };   /* the start of info[] in tsim.c */

enum { RAM_WORDS = 1536, REGS = 16, LINE_WORDS = 8 };
enum { PROGRAM, TABLES, RAM };                                       /* what a memory block holds */

typedef struct { u32 net, in[4]; u16 value, valid; } Rule;           /* in: bits of truth[]. For combination k of them the net is
                                                                        bit k of value, if bit k of valid is set */
typedef struct {
  u32 at[8], ac[8], dis;                                             /* bits of truth[] */
  u32 holds, start, rows, words;                                     /* start: first word of its contents */
  u32 lines;                                                         /* where its lines go: row lines, bl, blb, 8 words each */
} Block;

typedef struct {
  u32 *truth, *before;                                               /* now, and in the cycle before */
  const Rule *rule;
  const u32 *user_at, *user;                                         /* the rules that use bit k: user[user_at[k]] to user[user_at[k + 1]] */
  const Block *block;
  u8 *expected;                                                      /* one byte per net */
  const u8 *compared;                                                /* 255 for nets with a rule, 0 for the others */
  u8 *seen;                                                          /* which values a net has had: 1 for 0, 2 for 1 */
  u32 *list;                                                         /* room for the differences found: net + expected value << 30 */
  u32 *changes;                                                      /* room for the nets that change in T, as many as there are nets */
  u32 nets, rules, blocks, words, list_room, g_words, regs_at, ram_at;
} Plan;

typedef struct {                                                     /* times in ps after the clock edge */
  uint64_t events, sum_high, sum_low;
  u32 cycles, high, high_net, high_cycle, low, low_net, low_cycle;   /* the longest settling times, in which net and cycle */
} Stats;

static Plan plan;
static Stats stats;
static u32 differences;
static const u8 *t;                                                  /* the values of engine T, one byte per net */

static inline u32 look(u32 bit) { return (plan.truth[bit / 32] >> bit % 32) & 1; }

static void apply(const Rule *r) {                                   /* 2: the inputs do not decide it, which must not happen */
  u32 k = look(r->in[0]) | look(r->in[1]) << 1 | look(r->in[2]) << 2 | look(r->in[3]) << 3;
  plan.expected[r->net] = (r->valid >> k) & 1 ? (r->value >> k) & 1 : 2;
}

/* Row and column lines of a memory block. A row is open if no address transistor pulls it low. */
static void add_lines(const Block *b) {
  const u32 *memory = (b->holds == RAM ? g_ram() : b->holds == TABLES ? g_tables() : g_rom()) + b->start;
  u32 *row = plan.truth + b->lines, *bl = row + LINE_WORDS, *blb = bl + LINE_WORDS, at = 0, ac = 0;
  for (u32 k = 0; k < 8; k++) { at |= look(b->at[k]) << k; ac |= look(b->ac[k]) << k; }
  for (u32 w = 0; w < LINE_WORDS; w++) { row[w] = 0; bl[w] = blb[w] = ~0u; }
  if (look(b->dis)) return;
  for (u32 r = 0; r < b->rows; r++) {
    if ((r & ac) || (~r & at)) continue;
    row[r / 32] |= 1u << r % 32;
    for (u32 w = 0; w < b->words; w++) {
      u32 ones = memory[r * b->words + w];
      if (b->holds == RAM) { bl[w] &= ones; blb[w] &= ~ones; }
      else bl[w] &= ~ones;                                           /* a one is a transistor that pulls down */
    }
  }
}

/* Runs the next cycle on G and collects its settled values. At that point the store
   of the cycle is in the RAM already, but the registers are still the old ones. */
static void next_truth(void) {
  memcpy(plan.truth + plan.regs_at, g_regs(), REGS * sizeof(u32));
  g_step(1);
  memcpy(plan.truth, g_words(), plan.g_words * sizeof(u32));
  memcpy(plan.truth + plan.ram_at, g_ram(), RAM_WORDS * sizeof(u32));
  for (u32 b = 0; b < plan.blocks; b++) add_lines(&plan.block[b]);
}

static inline u8 wrong(u32 n) { return (t[n] ^ plan.expected[n]) & plan.compared[n]; }

/* Brings the expected values up to date where truth[] has changed. Returns whether one of them is not met. */
static u32 update(void) {
  enum { PIECE = 64 };                                               /* most pieces of truth[] have not changed at all */
  u8 bad = 0;
  for (u32 at = 0; at < plan.words; at += PIECE) {
    u32 end = at + PIECE < plan.words ? at + PIECE : plan.words;
    if (!memcmp(plan.truth + at, plan.before + at, (end - at) * sizeof(u32))) continue;
    for (u32 w = at; w < end; w++)
      for (u32 m = plan.truth[w] ^ plan.before[w]; m; m &= m - 1) {
        u32 bit = 32 * w + (u32)__builtin_ctz(m);
        for (u32 k = plan.user_at[bit]; k < plan.user_at[bit + 1]; k++) {
          apply(&plan.rule[plan.user[k]]);
          bad |= wrong(plan.rule[plan.user[k]].net);
        }
      }
    memcpy(plan.before + at, plan.truth + at, (end - at) * sizeof(u32));
  }
  return bad;
}

/* The same for the nets that have changed in T. */
static u32 look_at_changes(void) {
  u32 n = t_changes();
  u8 bad = 0;
  if (n > plan.nets) return 1;                                       /* the list was too short */
  for (u32 k = 0; k < n; k++) {
    u32 x = plan.changes[k];
    bad |= wrong(x);
    plan.seen[x] |= (u8)(t[x] + 1);
  }
  return bad;
}

static u32 compare_all(void) {
  u8 bad = 0;
  differences = 0;
  for (u32 n = 0; n < plan.nets; n++) bad |= wrong(n);
  for (u32 n = 0; n < plan.nets; n++) plan.seen[n] |= (u8)(t[n] + 1);
  if (!bad) return 0;
  for (u32 n = 0; n < plan.nets; n++) {
    if (!wrong(n)) continue;
    if (differences < plan.list_room) plan.list[differences] = n | (u32)plan.expected[n] << 30;
    differences++;
  }
  return differences;
}

API void l_plan(const Plan *p) { plan = *p; }
API const Stats *l_stats(void) { return &stats; }
API void l_clear(void) { stats = (Stats){0}; }
API u32 l_differences(void) { return differences; }

/* Runs the next cycle on G alone and puts T into its settled state. Returns 0 if
   this state is complete and T agrees that nothing in it moves. Otherwise the
   nets that moved are on the list of differences. */
API u32 l_start(void) {
  next_truth();
  memset(plan.expected, 2, plan.nets);                               /* 2: T works it out */
  for (u32 r = 0; r < plan.rules; r++) apply(&plan.rule[r]);
  memcpy(plan.before, plan.truth, plan.words * sizeof(u32));
  t = t_values();
  u32 moved = t_inject(plan.expected);
  t_list_changes(plan.changes, plan.nets);
  return moved + compare_all();
}

/* Runs n cycles on both, the first of which has the number `cycle`. Stops after the
   first one in which they differ or in which T reports a problem. Returns the
   number of good cycles. All nets are compared after the first cycle and then
   after every `all_after` cycles. */
API u32 l_run(u32 cycle, u32 n, u32 high, u32 low, u32 all_after) {
  const u32 *info = t_info();
  for (u32 i = 0; i < n; i++) {
    u32 bad = t_cycle(high, low);                                    /* anything unusual makes us look at all nets */
    next_truth();
    bad |= update() | look_at_changes();
    if (bad || i == n - 1 || i % all_after == 0) bad |= compare_all();
    if (bad) return i;
    stats.events += info[EVENTS]; stats.sum_high += info[LAST_HIGH]; stats.sum_low += info[LAST_LOW];
    if (info[LAST_HIGH] > stats.high) { stats.high = info[LAST_HIGH]; stats.high_net = info[LAST_HIGH_NET]; stats.high_cycle = cycle + i; }
    if (info[LAST_LOW] > stats.low) { stats.low = info[LAST_LOW]; stats.low_net = info[LAST_LOW_NET]; stats.low_cycle = cycle + i; }
    stats.cycles++;
  }
  return n;
}
