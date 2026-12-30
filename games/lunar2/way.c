// Lunar: Eternal Blue - where to go next. The story sets its flags in a fixed order, so the first open step after the last finished
// one is where the player stands (guide/steps.txt). The exits of all maps carry the flags the game asks before it lets somebody
// through; only the ones that are open now count. Only reads the game's memory.
#include <stdlib.h>
#include <string.h>
#include "md.h"
#include "way.h"
#include "guide_data.h"

#define FLAGS 0x2EECC                      // one bit each, lowest bit first; numbers from 0x700 on are kept apart
#define FLAGS7 0x2EB32
#define SHIP 0x2F01C                       // map, x, y of the parked ship
#define DESTINY 0x0F00
static unsigned p16(unsigned a) { return (unsigned)(C.prg[a] << 8 | C.prg[a + 1]); }
static int flag(unsigned f) { return f < 0x700 ? C.prg[FLAGS + (f >> 3)] >> (f & 7) & 1 : C.prg[FLAGS7 + ((f - 0x700) >> 3)] >> (f & 7) & 1; }

#define MAX_EXITS 2100
static GuideExit ex[MAX_EXITS]; static uint16_t node[GUIDE_NODES]; static GuideWorld W;
static Way now;

static int find_step(void) {
    int s = 0;
    for (int i = 0; i < eb_steps; i++) if (!eb_step[i].any && flag(eb_step[i].flag)) s = i + 1;
    while (s < eb_steps && flag(eb_step[s].flag)) s++;
    return s;
}
static int can_fly(void) { return flag(0x85) && (!flag(0x92) || flag(0x9C)) && (!flag(0xA6) || flag(0xA8)) && (!flag(0xBB) || flag(0xC1)); }
static int open_now(const EbExit *e) {
    for (int i = 0; i < e->ncond; i++) {
        unsigned c = eb_cond[e->cond + i], from = eb_map[eb_node[e->from]]; int r;
        if (c == EB_BOARD) r = flag(0x83) && from == p16(SHIP);
        else if (c == EB_HELM) r = can_fly() && eb_map[eb_node[e->to]] == p16(SHIP);
        else r = flag(c & 0x7FFF) == !(c & EB_NOT);
        if (!r) return 0;
    }
    return 1;
}
// where the goal is now: a person may stand elsewhere than in the table. Returns 1 when the person is there, 0 when not to be seen from here,
// -1 when the player stands beside the place and nobody is there: then nothing is marked
static int whereis(const EbGoal *g, int prow, int pcol, int16_t *row, int16_t *col) {
    int d = 1 << 30, e;
    *row = g->row; *col = g->col;
    if (g->row < 0 || !g->who) return 0;
#ifdef WAY_NO_PEOPLE                                                // guide/follow.py: only the table, no game
    return 0;
#endif
    for (int i = 0; i < 32; i++) {                                 // the people of this map
        const uint8_t *q = &C.word[0x2E500 + i * 0xF8];
        if (q[0] != 1 || (unsigned)(q[0xD0] << 8 | q[0xD1]) != g->who) continue;
        int r = SPOT(q[0x52] << 8 | q[0x53]), c = SPOT(q[0x4E] << 8 | q[0x4F]);
        if (r >= 0 && c >= 0 && (e = (r - g->row) * (r - g->row) + (c - g->col) * (c - g->col)) < d) { d = e; *row = (int16_t)r; *col = (int16_t)c; }
    }
    return d < 1 << 30 ? 1 : abs(prow - g->row) < 7 && abs(pcol - g->col) < 9 ? -1 : 0;
}
static void world(const EbStep *s) {
    int n = 0;
    for (int i = 0; i < eb_exits && n < MAX_EXITS - 64; i++) {
        const EbExit *e = &eb_exit[i];
        if (!open_now(e)) continue;
        ex[n] = (GuideExit){ e->from, e->to, e->r0, e->c0, e->r1, e->c1 };
        if (e->ncond == 1 && eb_cond[e->cond] == EB_BOARD) { ex[n].r0 = ex[n].r1 = (int16_t)SPOT((int)p16(SHIP + 4)); ex[n].c0 = ex[n].c1 = (int16_t)SPOT((int)p16(SHIP + 2)); }
        n++;
    }
    for (int i = 0; i < s->ngoal; i++) {                           // all places of the goal lead to one more node, the goal itself
        const EbGoal *g = &eb_goal[s->goal + i]; int16_t r = g->row < 0 ? 0 : g->row, c = g->row < 0 ? 0 : g->col;
        ex[n++] = (GuideExit){ g->node, (uint16_t)eb_nodes, r, c, r, c };
    }
    memcpy(node, eb_node, (size_t)eb_nodes * 2); node[eb_nodes] = (uint16_t)eb_maps;
    W = (GuideWorld){ ex, n, node, eb_nodes + 1, 1 };
    guide_goal(&W, eb_nodes);
}
static int world_map(unsigned map) { for (int i = eb_air; i < eb_maps; i++) if (eb_map[i] == map) return 1; return 0; }
const Way *way_now(const uint8_t *blocked, int rows, int cols, int x, int y, unsigned changed) {
    static uint32_t key; static int step = -1, idx = -1, at = -1, fr, fc;
    unsigned map = p16(0x2E6B8); int s = find_step(), flying = flag(EB_FLY), row = SPOT(y), col = SPOT(x);
    if (blocked) {                                                 // on a slope, or at the foot of a mountain: count from the next free spot
        int r = row, c = col, d = 99;
        for (int i = -3; i <= 3; i++) for (int k = -3; k <= 3; k++)
            if (row + i >= 0 && row + i < rows && col + k >= 0 && col + k < cols && !blocked[(row + i) * cols + col + k] && i * i + k * k < d) d = i * i + k * k, r = row + i, c = col + k;
        row = r; col = c;
    }
    uint32_t h = 2166136261u;
    for (unsigned i = 0; i < 0xE0; i++) h = (h ^ C.prg[FLAGS + i]) * 16777619u;
    h = ((h ^ map) * 16777619u ^ changed) * 16777619u ^ (uint32_t)(rows * 4099 + cols) ^ (blocked ? 0x5555u : 0) ^ p16(SHIP) << 8 ^ p16(SHIP + 2) ^ p16(SHIP + 4) << 16;
    int16_t gr[8], gc[8]; int ng = 0, seen[8];
    if (s < eb_steps) for (; ng < eb_step[s].ngoal && ng < 8; ng++) {
        const EbGoal *g = &eb_goal[eb_step[s].goal + ng]; gr[ng] = g->row; gc[ng] = g->col;
        seen[ng] = eb_map[g->map] == map ? whereis(g, row, col, &gr[ng], &gc[ng]) : 0;
    }
    if (blocked && now.how && (now.sure ? guide_lost(row, col) : row / 4 != fr || col / 4 != fc)) key = ~h;     // somewhere else than before
    if (h != key || s != step) {
        fr = row / 4; fc = col / 4;
        key = h; step = s; idx = at = -1;
        for (int i = 0; i < (flying ? eb_maps : eb_air); i++) if (eb_map[i] == map) idx = i;   // the world maps are there twice: on foot, and from eb_air on for the ship
        memset(&now, 0, sizeof now); now.what = now.where = ""; now.row = -1; now.sure = 0;
        if (s >= eb_steps) return &now;
        const EbStep *t = &eb_step[s]; const EbGoal *best = 0; int bd = 0;
        now.what = t->what; now.where = t->where;
        if (idx < 0 || !blocked) return &now;
        for (int i = 0; i < ng; i++) {                             // is it here?
            const EbGoal *g = &eb_goal[t->goal + i]; int d = (gr[i] - row) * (gr[i] - row) + (gc[i] - col) * (gc[i] - col);
            if (g->map == idx && (!best || d < bd)) best = g, bd = d, at = i;
        }
        if (best && best->row < 0) return &now;                    // the place itself is the goal, the text says the rest
        GuideWay w = { 0 };
        world(t); w = guide_way(idx, blocked, rows, cols, row, col, best ? idx : -1, best ? gr[at] : 0, best ? gc[at] : 0);
        if (w.how == GUIDE_NONE) return &now;
        if (w.how == GUIDE_LEAVE && !w.row && !w.col) return &now;  // a scene takes one there: no place to mark
        now.how = w.how; now.sure = w.trail; now.row = w.row; now.col = w.col;
        if (w.how == GUIDE_LEAVE && w.to >= 0 && w.to < eb_maps) {
            if (eb_map[w.to] == DESTINY && p16(SHIP) == map && flag(0x83)) now.where = "Board the Destiny first";
            else if (map == DESTINY && w.row >= 47 && w.row <= 49) now.where = "Take the Destiny's helm";
            else if (flying) now.where = "Fly to the red dot";
            if (!now.sure && !flying && !world_map(map)) now.where = "No open way yet";
        }
    }
    if (now.how == GUIDE_HERE && at >= 0 && at < ng) {             // people walk about, and some are not there yet
        static Way none;
        now.row = gr[at]; now.col = gc[at];
        if (seen[at] < 0) { none = now; none.how = GUIDE_NONE; none.sure = 0; none.row = -1; return &none; }
    }
    return &now;
}
