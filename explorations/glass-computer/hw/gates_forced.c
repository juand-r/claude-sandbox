/* The part of the broken-chip variant that stands before the generated file.
   hw/gates_forced.py puts it in front of the output of hw/gates.py. */
#include <stdint.h>
#define FORCED
enum { FORCE_WORDS = /*FORCE_WORDS*/0 };

/* Nets that are held at a value: bit i of held[w] says that net i of word w is held,
   bit i of level[w] at which value. build/gates_forced.json gives word and bit. */
static uint32_t held[FORCE_WORDS], level[FORCE_WORDS];

/* A broken chip can open two rows of the RAM at once or pull a bit both ways. What
   happens then is a matter of currents, which this engine does not know. It notes
   the clash, and g_run stops. */
static uint32_t clash, wrote;
#define IMPOSSIBLE() (clash = 1)
#define WROTE() (wrote = 1)
/*FRAME*/
static uint32_t may_skip;

EXPORT uint32_t *g_held(void) { return held; }
EXPORT uint32_t *g_level(void) { return level; }
EXPORT uint32_t g_clash(void) { return clash; }
EXPORT void g_no_clash(void) { clash = 0; }
/* Allow the short cut through the time asleep. Only for nets outside the timer, the
   tone generator and the key synchronisers, because there the short cut computes
   what the gates would do, and a broken gate would be passed over. */
EXPORT void g_may_skip(uint32_t on) { may_skip = on; }

/* Did a cycle asleep change nothing but the counters, and those as sleep_on says? */
static int quiet(State before, const State *after)
{
    if (wrote) return 0;
    sleep_on(&before, 1);
    const uint32_t *a = &before.pc, *b = &after->pc;
    for (unsigned i = 0; i < sizeof(State) / sizeof(uint32_t); i++)
        if (a[i] != b[i]) return 0;
    return 1;
}

/* As g_run in hw/gates_frame.c, but it stops at a clash and takes the short cut
   only when it is allowed and when the last cycle was quiet. */
EXPORT uint32_t g_run(uint32_t n)
{
    State s = state;
    uint32_t done = 0;
    while (done < n && !clash && (!s.halted || pad_reset)) {
        State before = s;
        wrote = 0;
        int what = done + 1 < n ? cycle(&s, 0, 1) : HALTS;
        if (what == HALTS) full_cycle(&s, words, 1);
        done++;
        if (what == SLEPT && may_skip && !pad_reset && s.k1 == pad_key && s.k2 == pad_key && quiet(before, &s)) {
            uint32_t asleep = TICK_MASK - (s.time & TICK_MASK), left = n - done - 1;
            uint32_t k = asleep < left ? asleep : left;
            sleep_on(&s, k);
            done += k;
        }
    }
    state = s;
    return done;
}
