/* Runs engine T next to engine G and compares them at the settled point of every
   cycle. Prepared and called by lockstep.py.

   All expected values come from engine G: its words, its registers and its RAM.
   Nets that G does not keep follow from these: nodes inside cells by a truth table
   of the cell's inputs, the lines inside the memory blocks from address and
   contents. Everything expected stands in the array truth[], and the tables from
   lockstep.py say which bit there belongs to which net of T. Not compared are the
   nets between two transistors of a stack: they work no gate and may keep an old
   charge.

   The RAM has too many cells to look at all of them in every cycle. T lists the
   cells that changed, and G's RAM is compared with a copy from the cycle before.
   A cell that changed in neither engine is as equal as it was. */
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
u32 t_inject(const u8 *values), t_cycle(u32 high, u32 low), t_watched_count(void);
const u32 *t_info(void), *t_watched(void);
const u8 *t_values(void);
void t_watch(u32 net);
enum { LAST_HIGH, LAST_LOW, LAST_HIGH_NET, LAST_LOW_NET, EVENTS };        /* the start of info[] in tsim.c */

enum { RAM_WORDS = 1536, REGS = 16, TRUTH = 1024, LINE_WORDS = 8 };
enum { PROGRAM, TABLES, RAM };                                            /* what a memory block holds */

typedef struct { u16 word; u8 bit, flip; } Place;                         /* a bit of truth[], inverted if flip is 1 */
typedef struct { u32 net; Place is; } Check;                              /* this net of T must have the value found there */
typedef struct { u32 net; Place in[4]; u32 value, valid; } Inner;         /* node in a cell: its value for every combination of the inputs */
typedef struct {
  Place at[8], ac[8], dis;
  u32 holds, start, rows, words;                                          /* start: first word of its contents */
  u32 truth;                                                              /* row lines, bl, blb: 8 words of truth[] each */
} Block;

typedef struct {
  const Check *check;
  const Inner *inner;
  const Block *block;
  const u32 *cell;                                                        /* nets of q and qb for every RAM bit, in the order of the bits */
  const u32 *cell_of;                                                     /* net -> its place in cell[] */
  u8 *state;                                                              /* room for one byte per net */
  u32 *list;                                                              /* room for the differences found: net + expected value << 30 */
  u32 nets, checks, inners, blocks, list_room, g_words, regs_at;
} Plan;

typedef struct {                                                          /* times in ps after the clock edge */
  uint64_t events, sum_high, sum_low;
  u32 cycles, high, high_net, high_cycle, low, low_net, low_cycle;        /* the longest settling times */
} Stats;

static Plan plan;
static Stats stats;
static u32 truth[TRUTH], ram_before[RAM_WORDS], listed;
static const u8 *t;                                                       /* the values of engine T */

static inline u32 look(Place p) { return ((truth[p.word] >> p.bit) & 1) ^ p.flip; }

static u32 inner_value(const Inner *n) {                                  /* 2: not decided by the inputs, which must not happen */
  u32 k = look(n->in[0]) | look(n->in[1]) << 1 | look(n->in[2]) << 2 | look(n->in[3]) << 3;
  return (n->valid >> k) & 1 ? (n->value >> k) & 1 : 2;
}

static u32 cell_value(u32 c) { return ((g_ram()[c / 64] >> (c / 2) % 32) & 1) ^ (c & 1); }

/* Row and column lines of a memory block. A row is open if no address transistor pulls it low. */
static void lines_of(const Block *b) {
  const u32 *memory = (b->holds == RAM ? g_ram() : b->holds == TABLES ? g_tables() : g_rom()) + b->start;
  u32 *row = truth + b->truth, *bl = row + LINE_WORDS, *blb = bl + LINE_WORDS, at = 0, ac = 0;
  for (u32 k = 0; k < 8; k++) { at |= look(b->at[k]) << k; ac |= look(b->ac[k]) << k; }
  for (u32 w = 0; w < LINE_WORDS; w++) { row[w] = 0; bl[w] = blb[w] = ~0u; }
  if (look(b->dis)) return;
  for (u32 r = 0; r < b->rows; r++) {
    if ((r & ac) || (~r & at)) continue;
    row[r / 32] |= 1u << r % 32;
    for (u32 w = 0; w < b->words; w++) {
      u32 ones = memory[r * b->words + w];
      if (b->holds == RAM) { bl[w] &= ones; blb[w] &= ~ones; }
      else bl[w] &= ~ones;                                                /* a one is a transistor that pulls down */
    }
  }
}

/* Runs the next cycle on G and fills truth[] with its settled values. At that point
   the store of the cycle is in the RAM, but the registers are still the old ones. */
static void next_truth(void) {
  memcpy(truth + plan.regs_at, g_regs(), REGS * sizeof(u32));
  g_step(1);
  memcpy(truth, g_words(), plan.g_words * sizeof(u32));
  for (u32 b = 0; b < plan.blocks; b++) lines_of(&plan.block[b]);
}

static inline void compare(u32 net, u32 expected) {
  if (t[net] == expected) return;
  if (listed < plan.list_room) plan.list[listed] = net | expected << 30;
  listed++;
}

static void compare_everything(void) {
  const u32 *changed = t_watched(), *ram = g_ram();
  listed = 0;
  for (u32 i = 0; i < plan.checks; i++) compare(plan.check[i].net, look(plan.check[i].is));
  for (u32 i = 0; i < plan.inners; i++) compare(plan.inner[i].net, inner_value(&plan.inner[i]));
  for (u32 i = 0, n = t_watched_count(); i < n; i++) compare(changed[i], cell_value(plan.cell_of[changed[i]]));
  for (u32 w = 0; w < RAM_WORDS; w++) {
    if (ram[w] == ram_before[w]) continue;
    ram_before[w] = ram[w];
    for (u32 c = 64 * w; c < 64 * w + 64; c++) compare(plan.cell[c], cell_value(c));
  }
}

API void l_plan(const Plan *p) { plan = *p; }
API const Stats *l_stats(void) { return &stats; }
API u32 l_differences(void) { return listed; }

/* Runs the next cycle on G alone and puts T into its settled state. Returns 0 if
   this state is complete and T agrees that nothing in it moves. Otherwise the
   nets that moved are on the list of differences. */
API u32 l_start(void) {
  next_truth();
  memset(plan.state, 2, plan.nets);
  for (u32 i = 0; i < plan.checks; i++) plan.state[plan.check[i].net] = (u8)look(plan.check[i].is);
  for (u32 i = 0; i < plan.inners; i++) plan.state[plan.inner[i].net] = (u8)inner_value(&plan.inner[i]);
  for (u32 c = 0; c < 64 * RAM_WORDS; c++) { plan.state[plan.cell[c]] = (u8)cell_value(c); t_watch(plan.cell[c]); }
  memcpy(ram_before, g_ram(), sizeof ram_before);
  stats = (Stats){0};
  t = t_values();
  u32 wrong = t_inject(plan.state);
  compare_everything();
  return wrong + listed;
}

/* Runs n cycles on both. Stops after the first cycle in which they differ or in
   which T reports a problem. Returns the number of good cycles. */
API u32 l_run(u32 n, u32 high, u32 low) {
  const u32 *info = t_info();
  for (u32 i = 0; i < n; i++) {
    next_truth();
    u32 problems = t_cycle(high, low);
    compare_everything();
    if (problems || listed) return i;
    stats.events += info[EVENTS]; stats.sum_high += info[LAST_HIGH]; stats.sum_low += info[LAST_LOW];
    if (info[LAST_HIGH] > stats.high) { stats.high = info[LAST_HIGH]; stats.high_net = info[LAST_HIGH_NET]; stats.high_cycle = stats.cycles; }
    if (info[LAST_LOW] > stats.low) { stats.low = info[LAST_LOW]; stats.low_net = info[LAST_LOW_NET]; stats.low_cycle = stats.cycles; }
    stats.cycles++;
  }
  return n;
}
