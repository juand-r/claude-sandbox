/* Engine G: every gate of the Glass chip, once per clock cycle.

   The function `cycle` below is generated from build/netlist.json by hw/gates.py.
   Everything else in this file is written by hand and belongs to
   hw/gates_frame.c: the state, the behaviour of the memory blocks (transistors
   in hw/macros.py), and the interface of docs/ARCHITECTURE.md, section 7.3.

   All values are settled values: what the nets hold with the clock low, just
   before the rising edge that ends the cycle. */
#include <stdint.h>

#define EXPORT __attribute__((visibility("default"))) __attribute__((used))
#define INLINE static inline __attribute__((always_inline))

/* hw/gates_forced.c makes a variant of a broken chip and defines these for itself. */
#ifndef FORCED
#define IMPOSSIBLE() __builtin_trap()   /* something that a sound chip never does */
#define WROTE()                         /* a register or the RAM is written */
#endif

enum { ROM_WORDS = 4096, TABLE_WORDS = 512, BANK_WORDS = 256, RAM_ROWS = 192, ROW_WORDS = 8, RAM_WORDS = RAM_ROWS * ROW_WORDS, REGS = 16 };
enum { TICK_MASK = 0x3FFF };            /* a tick comes when these bits of the time are all one */

static uint32_t rom[ROM_WORDS], tables[TABLE_WORDS], ram[RAM_WORDS], regs[REGS];

typedef struct { uint32_t pc, time, tone_p, tone_c, spk, k1, k2, halted, fault; } State;
static State state;
static uint32_t pad_reset, pad_key;

/* ---- the memory blocks ----

   A row is open when none of its address transistors pulls it low: at[k] rules
   out the rows with bit k zero, ac[k] those with bit k one. With dis high no row
   is open. */

/* Which read lines a bank of the program or table memory pulls low. */
INLINE uint32_t bank_pull(const uint32_t *bank, uint32_t at, uint32_t ac, uint32_t dis, uint32_t en)
{
    if (dis | !en) return 0;
    if ((at ^ ac) == BANK_WORDS - 1) return bank[at];
    uint32_t pull = 0;                  /* no proper address: maybe several rows */
    for (uint32_t r = 0; r < BANK_WORDS; r++)
        if (!(r & ac) && !(~r & at)) pull |= bank[r];
    return pull;
}

/* Two open rows would destroy each other's bits. That is not a state this
   simulator can describe, so it stops. */
INLINE uint32_t open_row(uint32_t at, uint32_t ac)
{
    if ((at ^ ac) != 0xFF) IMPOSSIBLE();
    return at;
}

INLINE uint32_t ram_pull(uint32_t at, uint32_t ac, uint32_t dis, uint32_t ws)
{
    if (dis) return 0;
    uint32_t row = open_row(at, ac), pull = 0;
    if (row >= RAM_ROWS) return 0;
    for (; ws; ws &= ws - 1) pull |= ram[row * ROW_WORDS + __builtin_ctz(ws)];
    return pull;
}

INLINE void ram_write(uint32_t at, uint32_t ac, uint32_t dis, uint32_t we, uint32_t d, uint32_t dn)
{
    if (dis | !we) return;
    uint32_t row = open_row(at, ac);
    WROTE();
    if (row >= RAM_ROWS) return;
#ifndef FORCED
    if (d != ~dn) IMPOSSIBLE();
#endif
    for (; we; we &= we - 1) {          /* in every open byte d pulls a bit up and dn pulls it down */
        uint32_t i = __builtin_ctz(we), byte = 0xFFu << 8 * (i % 4), *word = &ram[row * ROW_WORDS + i / 4];
        if (d & dn & byte) IMPOSSIBLE();
        *word = (*word & ~(dn & byte)) | (d & byte);
    }
}

/* ---- the registers ---- */

/* Which read lines the selected registers pull low. */
INLINE uint32_t selected(uint32_t select)
{
    uint32_t pull = 0;
    for (; select; select &= select - 1) pull |= regs[__builtin_ctz(select)];
    return pull;
}

/* While its word line is high, a register takes the bit lines. */
INLINE void write_register(uint32_t line, uint32_t r, uint32_t w, uint32_t wn, uint32_t mask)
{
    if (!line) return;
    WROTE();
    if ((w ^ wn) != mask) IMPOSSIBLE();
    regs[r] = (regs[r] & ~mask) | w;
}

/* Carries of a ripple chain by an ordinary addition. Bit i of g says that a
   carry goes into bit i in any case, bit i of p that it does if one goes into
   bit i - 1. This is only a first guess: the gates of the chain are evaluated
   with it, and again until none of them changes. */
INLINE uint32_t carries(uint32_t g, uint32_t p)
{
    g >>= 1, p >>= 1;
    return (g + p) ^ g ^ p;
}

/* ---- the gates ---- */

enum { WORDS = /*WORDS*/0 };            /* number of buses in the netlist */
static uint32_t words[WORDS];
enum { RAN, SLEPT, HALTS };             /* what `cycle` returns */

/* One clock cycle. With `out`, the settled value of every bus goes there. With
   `commit` zero the state stays as it is. Without `out`, a cycle that halts the
   machine is not carried out, so that the caller can repeat it with `out`. */
INLINE int cycle(State *s, uint32_t *out, int commit)
{
/*GENERATED*/
}

static __attribute__((noinline)) void full_cycle(State *s, uint32_t *out, int commit) { cycle(s, out, commit); }

/* k cycles of a sleeping machine whose keys have settled: only the counters move. */
static void sleep_on(State *s, uint32_t k)
{
    s->time += k;
    if (k <= s->tone_c) {
        s->tone_c -= k;
        return;
    }
    uint32_t later = k - s->tone_c - 1, half_period = s->tone_p + 1;
    s->tone_c = s->tone_p - later % half_period;
    s->spk = s->tone_p ? (s->spk + 1 + later / half_period) & 1 : 0;
}

/* ---- the interface ---- */

EXPORT uint32_t *g_words(void) { return words; }
EXPORT uint32_t *g_rom(void) { return rom; }
EXPORT uint32_t *g_tables(void) { return tables; }
EXPORT uint32_t *g_ram(void) { return ram; }
EXPORT uint32_t *g_regs(void) { return regs; }
EXPORT uint32_t *g_state(void) { return &state.pc; }
EXPORT void g_set_reset(uint32_t on) { pad_reset = on != 0; }
EXPORT void g_set_keys(uint32_t bits) { pad_key = bits & 0x3F; }

EXPORT void g_power_up(void)
{
    uint32_t v = 0x9E3779B9;
    for (int i = 0; i < RAM_WORDS + REGS - 1; i++) {
        v ^= v << 13, v ^= v >> 17, v ^= v << 5;
        if (i < RAM_WORDS) ram[i] = v;
        else regs[1 + i - RAM_WORDS] = v;
    }
    regs[0] = 0;
    state = (State){0};
    pad_reset = pad_key = 0;
}

EXPORT void g_settle(void)
{
    State s = state;
    full_cycle(&s, words, 0);
}

/* Exactly n cycles, also when the machine has halted. Not in the contract; for tests. */
EXPORT void g_step(uint32_t n)
{
    while (n--) full_cycle(&state, words, 1);
}

#ifndef FORCED
EXPORT uint32_t g_run(uint32_t n)
{
    State s = state;
    uint32_t done = 0;
    while (done < n && (!s.halted || pad_reset)) {
        /* The last cycle of a run, and one that halts, also write all words. */
        int what = done + 1 < n ? cycle(&s, 0, 1) : HALTS;
        if (what == HALTS) full_cycle(&s, words, 1);
        done++;
        if (what == SLEPT && !pad_reset && s.k1 == pad_key && s.k2 == pad_key) {
            uint32_t asleep = TICK_MASK - (s.time & TICK_MASK), left = n - done - 1;
            uint32_t k = asleep < left ? asleep : left;
            sleep_on(&s, k);
            done += k;
        }
    }
    state = s;
    return done;
}
#endif
