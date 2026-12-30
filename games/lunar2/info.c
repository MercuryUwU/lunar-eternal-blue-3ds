// Lunar: Eternal Blue - the pages of the bottom screen, and what is on screen (for START = skip dialogue).
// The game itself runs on the sub CPU, so its variables are in program RAM (C.prg) and word RAM (C.word, sub address
// 0x80000). Everything is only read; nothing is ever written to the game's memory.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include "md.h"
#include "rpg.h"
#include "way.h"

static unsigned r8(unsigned a) { return a < 0x80000 ? C.prg[a] : a < 0xC0000 ? C.word[a - 0x80000] : 0; }
static unsigned r16(unsigned a) { return r8(a) << 8 | r8(a + 1); }
static unsigned r32(unsigned a) { return r16(a) << 16 | r16(a + 2); }
static unsigned p16(const uint8_t *p) { return (unsigned)(p[0] << 8 | p[1]); }

// ---------------------------------------------------------------- what is going on
#define PARTY   0xB334                 // 6 entries of 8 bytes: in use, -, address of the object
#define PERSON  0x82A3C                // objects of the party, 0x154 bytes each; +0xD0 is the character's record
#define WINDOWS 0xAC480                // objects of text boxes and menus, 0xD0 bytes each; +0xA is the script or code they run
#define PEOPLE  0xAE500                // objects of the other people on the map, 0xF8 bytes each
#define FOES    0x31C80                // objects of the enemies, 0x126 bytes each; +0xD0 HP, +0xD2 most HP, +0x11F low half: group 1 or 2
#define FOE_KIND 0x2E53C               // what the two groups are: numbers in the list of names at 0x80100
// the field program with its scripts is in memory (a film or the title replaces it)
static int field_loaded(void) { return r32(0x39BDE) == 0x00014F00 && r32(0x39BE2) == 0x10194606; }
static int in_battle(void) { return r32(PARTY + 2) >= 0x80000 && r32(r32(PARTY + 2) + 0xA) >= 0x40000 && r32(0x31D00); }
int info_talk(void) {
    if (!field_loaded()) return TALK_NONE;
    if (r8(0x2E76C)) return TALK_CHOICE;                           // a list of answers is open
    int page = 0, text = 0, still = 0;
    for (unsigned k = 0, a = WINDOWS; k < 32; k++, a += 0xD0) {
        if (r8(a) != 1) continue;
        unsigned s = r32(a + 0xA);
        if (s >= 0x1A000 && s < 0x2E000) return TALK_CHOICE;       // a window that runs code: menus, shops, saving, the orders in a battle
        if (s == 0x39BE0) page = 1;                                // the arrow at the end of a page
        else if (s >= 0x39500 && s < 0x39860) text = 1;
        else if (s == 0x399B8) still = 1;                          // a box that stays: around the list of a shop, too
    }
    static int kept;
    kept = still && !page && !text ? kept + 1 : 0;
    if (page) return TALK_WAIT;
    if (kept > 90) return TALK_CHOICE;
    if (text || r8(0x2E752) == 0xFF) return TALK_BUSY;
    if (!r8(0x2E73D)) return TALK_EVENT;                           // an event of the map runs
    unsigned h = r32(PERSON + 0xA);
    return r8(PERSON) != 1 || h == 0x37FF2 ? TALK_EVENT : TALK_NONE;   // Hiro is moved by a scene
}

// ---------------------------------------------------------------- the copy the pages are drawn from
#define CELLS 0x7000
#define SIZES 8
static const uint8_t size_of[SIZES] = { 16, 12, 8, 6, 4, 3, 2, 1 };        // a block's pictures, so many pixels wide ...
static const uint16_t pic_at[SIZES] = { 0, 256, 400, 464, 500, 516, 525, 529 };    // ... and where each starts
#define PICS 530
typedef struct { uint8_t id, level, magic[16], gear[6], item[12]; uint16_t hp, hpm, mp, mpm; uint32_t exp; } Who;
typedef struct { uint16_t x, y; } Dot;
static struct {
    int ok, n, ndot, battle, nfoe;
    uint32_t silver, magexp;
    Who who[6];
    uint8_t bag[72];
    uint16_t x, y;
    char place[20];
    struct { uint8_t name, no; uint16_t hp, hpm; } foe[5];         // no: 1, 2 ... when there are several of a kind
} I;
static Dot dots[24];
static struct {                                                    // names, descriptions and portraits, read from the player's disc once
    int step, ok;
    uint8_t face[15 * 0x4A0 + 2048 * 2], text[0x6000 + 2048 * 2];
} D;
#define IDATA    0xF9D6                                            // first sector of IDATA.BIN; offsets in that file:
#define F_FACE   0x288A                                            // portraits: 16 colours, 6 x 6 tiles
#define F_FOE    0x14F56                                           // names of all enemies
#define F_MAGTXT 0x168CE
#define F_ITMTXT 0x16ED0
#define F_ITEM   0x19282
#define F_MAGIC  0x1A0B0
#define F_END    0x1A8CA
#define FACE_SEC (F_FACE >> 11)
#define FACE_N   (((F_FACE + 15 * 0x4A0 - 1) >> 11) - FACE_SEC + 1)
#define TEXT_SEC (F_FOE >> 11)
#define TEXT_N   ((F_END >> 11) - TEXT_SEC + 1)
static uint16_t face[15][48 * 48];
static struct {
    unsigned changed;                                      // counts changes of the cells; map pixels per screen pixel when it was last drawn, * 2
    int ok, load, step, age, cols, rows, bcols, brows;             // load: the next map is on its way, and the old one stays in the picture; step: blocks done since its pictures last changed
    unsigned key, map;
    uint8_t a[CELLS], b[CELLS];                                    // the cells of the front and the back layer
    struct { uint16_t c[512][PICS]; uint8_t al[512][PICS], have[512]; } set[2];     // each 16 x 16 block in all sizes, one after the other, and how much
    int cur;                                                       // each point covers (0..4): of this map, and of the next one while it is coming in
    int r0, c0, r1, c1;                                            // the part of it that is not empty
    uint8_t light5[32], light6[64];                                // dark caves are shown brighter than they are
    uint32_t tile[512]; uint16_t def[512], pal[64];                         // samples of the tiles and the blocks, to see whether they are still coming in
} M;
static int zoom, sel = -1, isel = -1;

static uint16_t col565(unsigned w) { return (uint16_t)((w >> 1 & 7) * 36 >> 3 << 11 | ((w >> 5 & 7) * 36 >> 2) << 5 | (w >> 9 & 7) * 36 >> 3); }
static const char *text_at(unsigned off, int n, unsigned end);
static int data_poll(void) {                                       // one sector at a time, so that no picture is late
    static unsigned t;
    if (D.step >= FACE_N + TEXT_N || ++t % 3) return 0;
    int s = D.step++, ok = s < FACE_N ? disc_read(IDATA + FACE_SEC + s, D.face + s * 2048) : disc_read(IDATA + TEXT_SEC + s - FACE_N, D.text + (s - FACE_N) * 2048);
    (void)ok;
    if (D.step < FACE_N + TEXT_N) return 0;
    if (memcmp(text_at(F_MAGIC, 0, F_END), "   BOOMERANG", 12)) return 0;      // another version of the disc: numbers instead of names
    for (int k = 0; k < 15; k++) {
        const uint8_t *f = D.face + (F_FACE & 2047) + k * 0x4A0;
        for (int y = 0; y < 48; y++) for (int x = 0; x < 48; x++) {
            unsigned v = f[32 + ((y >> 3) * 6 + (x >> 3)) * 32 + (y & 7) * 4 + (x >> 1 & 3)];
            face[k][y * 48 + x] = col565(p16(f + (x & 1 ? v & 15 : v >> 4) * 2));
        }
    }
    D.ok = 1; return 1;
}
// the pictures of one 16 x 16 block. A colour is one number with red, green, blue (0..7 each) and "seen" in 16 bits each, so that
// four of them add up at once on the way to the smaller pictures. This has to be quick: a map has up to 512 blocks.
static uint64_t ink[64]; static uint16_t paint[64]; static uint32_t part_of[257];
static void inks(void) {                                           // the colours as they are now; call it before picture()
    if (!part_of[1]) for (unsigned n = 1; n < 257; n++) part_of[n] = (36u * 65536 + n - 1) / n;
    for (unsigned k = 0; k < 64; k++) {
        unsigned c = r16(0xAA080 + k * 2); paint[k] = col565(c);
        ink[k] = k & 15 ? (uint64_t)(c >> 1 & 7) | (uint64_t)(c >> 5 & 7) << 16 | (uint64_t)(c >> 9 & 7) << 32 | (uint64_t)1 << 48 : 0;
    }
}
static void points(const uint64_t *q, int n, int shift, uint16_t *o, uint8_t *co) {
    for (; n--; q++) {
        uint32_t lo = (uint32_t)*q, hi = (uint32_t)(*q >> 32), seen = hi >> 16;
        if (!seen) { *o++ = 0; *co++ = 0; continue; }
        uint32_t m = part_of[seen], r = (lo & 0xFFFF) * m >> 19, g = (lo >> 16) * m >> 18, b = (hi & 0xFFFF) * m >> 19;
        *o++ = (uint16_t)(r << 11 | g << 5 | b); *co++ = (uint8_t)((seen * 4 + (1u << shift >> 1)) >> shift);
    }
}
static void picture(unsigned meta, uint16_t *out, uint8_t *cover) {
    static uint64_t full[256], s12[144], s8[64], s6[36], s4[16], s3[9], s2[4], s1[1];
    int any = 0;
    for (unsigned t = 0; t < 4; t++) {
        unsigned w = r16(0xA6200 + meta * 8 + t * 2), pal = (w >> 13 & 3) * 16; const uint8_t *g = &V.vram[(w & 0x7FF) * 32];
        for (unsigned y = 0; y < 8; y++) {
            unsigned o = ((t >> 1) * 8 + y) * 16 + (t & 1) * 8; const uint8_t *l = g + (w & 0x1000 ? 7 - y : y) * 4; uint64_t *q = full + o;
            for (unsigned x = 0; x < 4; x++) {
                unsigned v = w & 0x800 ? l[3 - x] >> 4 | (l[3 - x] & 15) << 4 : l[x], i = v >> 4, k = v & 15; any |= (int)v;
                q[x * 2] = i ? ink[pal + i] : 0; q[x * 2 + 1] = k ? ink[pal + k] : 0;
                out[o + x * 2] = i ? paint[pal + i] : 0; out[o + x * 2 + 1] = k ? paint[pal + k] : 0;
                cover[o + x * 2] = i ? 4 : 0; cover[o + x * 2 + 1] = k ? 4 : 0;
            }
        }
    }
    if (!any) { memset(out + 256, 0, (PICS - 256) * 2); memset(cover + 256, 0, PICS - 256); return; }
    static const uint8_t weight[3][2] = { { 3, 1 }, { 2, 2 }, { 1, 3 } };
    for (int y = 0; y < 12; y++) for (int x = 0; x < 12; x++) {
        const uint64_t *a = full + (y / 3 * 4 + y % 3) * 16 + x / 3 * 4 + x % 3; const uint8_t *h = weight[x % 3], *v = weight[y % 3];
        s12[y * 12 + x] = (a[0] * h[0] + a[1] * h[1]) * v[0] + (a[16] * h[0] + a[17] * h[1]) * v[1];
    }
#define HALF(to, n, from) for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { const uint64_t *a = from + (y * n * 2 + x) * 2; to[y * n + x] = a[0] + a[1] + a[n * 2] + a[n * 2 + 1]; }
    HALF(s8, 8, full) HALF(s6, 6, s12) HALF(s4, 4, s8) HALF(s3, 3, s6) HALF(s2, 2, s4) HALF(s1, 1, s2)
    points(s12, 144, 4, out + 256, cover + 256); points(s8, 64, 2, out + 400, cover + 400); points(s6, 36, 6, out + 464, cover + 464); points(s4, 16, 4, out + 500, cover + 500);
    points(s3, 9, 8, out + 516, cover + 516); points(s2, 4, 6, out + 525, cover + 525); points(s1, 1, 8, out + 529, cover + 529);
}
static void shrink(int meta) { M.set[!M.cur].have[meta] = 1; picture((unsigned)meta, M.set[!M.cur].c[meta], M.set[!M.cur].al[meta]); }      // for the next map
static int refresh(int meta) {                                     // of this map; tells whether it looks clearly different from before
    static uint16_t c[PICS]; static uint8_t al[PICS]; int diff = 0; uint16_t *to = M.set[M.cur].c[meta]; uint8_t *ta = M.set[M.cur].al[meta];
    picture((unsigned)meta, c, al);
    for (int o = pic_at[4]; o < pic_at[5]; o++)
        diff += abs(al[o] - ta[o]) * 6 + (al[o] ? abs((c[o] >> 11) - (to[o] >> 11)) + abs((c[o] >> 6 & 31) - (to[o] >> 6 & 31)) + abs((c[o] & 31) - (to[o] & 31)) : 0);
    if (M.set[M.cur].have[meta] && diff < 48) return 0;             // moving water stays as it is
    memcpy(to, c, sizeof c); memcpy(ta, al, sizeof al); M.set[M.cur].have[meta] = 1; return 1;
}
static inline uint16_t blend(uint16_t b, uint16_t a, int al) {
    if (al >= 4) return a;
    if (!al) return b;
    return (uint16_t)(((b >> 11) * (4 - al) + (a >> 11) * al) >> 2 << 11 | ((b >> 5 & 63) * (4 - al) + (a >> 5 & 63) * al) >> 2 << 5 | ((b & 31) * (4 - al) + (a & 31) * al) >> 2);
}
#define BLOCK(p) (p16(p) >> 2 & 511)
static void content(void) {                                        // cut off the black rows and columns around a place
    M.r0 = M.rows; M.c0 = M.cols; M.r1 = M.c1 = 0; unsigned sum = 0, n = 0;
    for (int r = 0; r < M.rows; r++) for (int c = 0; c < M.cols; c++) {
        int k = BLOCK(M.a + (r * M.cols + c) * 2); unsigned v = 0;
        if (r < M.brows && c < M.bcols) v = M.set[M.cur].c[BLOCK(M.b + (r * M.bcols + c) * 2)][PICS - 1];
        v = blend((uint16_t)v, M.set[M.cur].c[k][PICS - 1], M.set[M.cur].al[k][PICS - 1]);
        if (!v) continue;
        sum += (v >> 11) * 2 + (v >> 5 & 63) * 2 + (v & 31); n++;
        if (r < M.r0) M.r0 = r;
        if (r >= M.r1) M.r1 = r + 1;
        if (c < M.c0) M.c0 = c;
        if (c >= M.c1) M.c1 = c + 1;
    }
    unsigned mean = n ? sum / n : 45, by = mean >= 45 ? 16 : mean < 18 ? 40 : 45 * 16 / mean;       // out of 219
    for (unsigned i = 0; i < 64; i++) { unsigned v = i * by / 16; M.light6[i] = (uint8_t)(v > 63 ? 63 : v); if (i < 32) M.light5[i] = (uint8_t)(v > 31 ? 31 : v); }
    if (M.r1 <= M.r0) { M.r0 = M.c0 = 0; M.r1 = M.rows; M.c1 = M.cols; }
}
static void place_poll(void) {                                     // event 0xC000 of every map writes its name into a saved game
    unsigned l = r32(0x2E924), b = r32(0x2E928);
    I.place[0] = 0;
    if (l >= 0x80000 || b >= 0x80000 || (l | b) & 1) return;
    for (int k = 0; k < 400 && l < 0x7FFF0; k++, l += 4) {
        unsigned id = r16(l), p = b + r16(l + 2);
        if (id == 0xFFFF) return;
        if (id != 0xC000 || p > 0x7FF00 || r8(p) != 0x20) continue;
        int n = 0, cap = 1; p += 2;
        for (; n < 19 && r8(p) >= 32 && r8(p) < 127; p++) { int c = (int)r8(p); I.place[n++] = (char)(cap ? c : tolower(c)); cap = !isalpha(c) && c != '\''; }
        I.place[n] = 0; if (!n) strcpy(I.place, "Carnival");      // the only place one walks in that has no name
        return;
    }
}
static int map_poll(void) {
    int aw = (int)r16(0xA9F04) / 2, ah = (int)r16(0xA9F06), bw = (int)r16(0xA9F08) / 2, bh = (int)r16(0xA9F0A);
    unsigned key = r16(0x2E6B8) << 16 ^ (unsigned)(aw * 512 + ah) ^ (unsigned)(bw * 512 + bh) * 77 ^ 0x40000000;
    if (r8(0x2E7CF)) { M.load = 1; M.key = 0; return 0; }          // the next map is being loaded
    if (key != M.key) {
        M.key = key; M.load = 1; M.step = 0; M.age = 0;
        if (aw < 1 || ah < 1 || aw * ah * 2 > CELLS) { M.load = -1; M.ok = 0; I.place[0] = 0; return 1; }
    }
    if (M.load < 0) return 0;
    if (M.load) {
        int moved = 0, dark = 0, lit = 0; static uint8_t used[512];
        for (unsigned k = 0; k < 512; k++) {
            uint32_t v; memcpy(&v, &V.vram[k * 128 + 12], 4); uint16_t d = (uint16_t)r16(0xA6200 + k * 8);
            moved += (v != M.tile[k]) + (d != M.def[k]) * 40; M.tile[k] = v; M.def[k] = d;
        }
        for (unsigned k = 0; k < 64; k++) { uint16_t v = (uint16_t)r16(0xAA080 + k * 2); moved += (v != M.pal[k]) * 8; M.pal[k] = v; }
        if (moved > 32 && ++M.age < 400) M.step = 0, memset(M.set[!M.cur].have, 0, 512);                                // a few are moving water
        int fa = aw * ah * 2, fb = bw < 1 || bh < 1 || bw * bh * 2 > CELLS ? 0 : bw * bh * 2;
        memset(used, 0, sizeof used); for (int i = 0; i < fa; i += 2) used[BLOCK(&C.word[0x18004 + i])] = 1;
        for (int i = 0; i < fb; i += 2) used[BLOCK(&C.word[0x1F104 + i])] = 1;
        inks();
        for (int k = 0; k < 40 && M.step < 512; M.step++) if (used[M.step]) shrink(M.step), k++;       // the blocks this map uses
        if (M.step >= 512) M.step++;
        for (unsigned k = 0; k < 64; k++) dark += V.cram[k] != r16(0xAA080 + k * 2), lit += V.cram[k] != 0;      // the game shows the place once everything is there
        if (M.step < 512 || ((dark > 8 || lit < 12) && M.step < 612)) return 0;       // or nothing has moved for a good while
        M.cur ^= 1; M.step = 0;
        M.cols = aw; M.rows = ah; M.bcols = bw; M.brows = bh; if (bw < 1 || bh < 1 || bw * bh * 2 > CELLS) M.bcols = M.brows = 0;
        memcpy(M.a, &C.word[0x18004], (size_t)(M.cols * M.rows) * 2);
        memcpy(M.b, &C.word[0x1F104], (size_t)(M.bcols * M.brows) * 2);
        M.map = r16(0x2E6B8); M.ok = 1; M.load = 0; M.changed++; place_poll(); content();
        return 1;
    }
    static uint16_t now[64]; static unsigned t; int c = 0, more = 0;                        // doors, chests, bridges: look at the rows around the player now and then
    if (++t % 8 == 0) {
        int r = (I.y >> 4) - 12 + (int)(t / 8 % 25);
        if (r >= 0 && r < M.rows) { size_t o = (size_t)(r * M.cols) * 2, n = (size_t)M.cols * 2; if (memcmp(M.a + o, &C.word[0x18004 + o], n)) { memcpy(M.a + o, &C.word[0x18004 + o], n); c = 1; more = 1; } }
        if (r >= 0 && r < M.brows) { size_t o = (size_t)(r * M.bcols) * 2, n = (size_t)M.bcols * 2; if (memcmp(M.b + o, &C.word[0x1F104 + o], n)) { memcpy(M.b + o, &C.word[0x1F104 + o], n); c = 1; more = 1; } }
    }
    M.changed += (unsigned)c;
    inks();
    if (more) {                                                    // new blocks
        int fa = M.cols * M.rows * 2, fb = M.bcols * M.brows * 2; const uint8_t *h = M.set[M.cur].have;
        for (int i = 0; i < fa; i += 2) if (!h[BLOCK(M.a + i)]) refresh(BLOCK(M.a + i));
        for (int i = 0; i < fb; i += 2) if (!h[BLOCK(M.b + i)]) refresh(BLOCK(M.b + i));
    }
    static int late, calm; int lit = 0, was = 0, same = 1;         // while the game fades to black, or flashes, the pictures stay
    for (unsigned k = 0; k < 64; k++) { uint16_t v = (uint16_t)r16(0xAA080 + k * 2); same &= v == now[k]; now[k] = v; lit += v != 0; was += M.pal[k] != 0; }
    calm = same ? calm + 1 : 0;
    if (calm == 3 && lit > was + 20) { M.key = 0; return c; }       // it was dark when we looked: once more, now in colour
    if (calm > 15 && lit * 4 > was * 3) for (int k = 0, n = 0; k < 64 && n < 5; k++) { M.step = (M.step + 1) & 511; if (M.set[M.cur].have[M.step]) late |= refresh(M.step), n++; }      // some pictures change later
    if (late && t % 16 == 0) { late = 0; c = 1; content(); }
    return c;
}
static void foes_poll(void) {                                      // up to 5 enemies in two groups, each group of one kind
    memset(I.foe, 0, sizeof I.foe); I.nfoe = 0;
    for (unsigned k = 0; k < 5; k++) {
        unsigned a = FOES + k * 0x126, hp = r16(a + 0xD0), m = r16(a + 0xD2), g = r8(a + 0x11F) & 15;
        if (r8(a) != 1 || !m || m > 60000 || !hp || hp > m || !g || g > 2) continue;
        int no = 1; for (int i = 0; i < I.nfoe; i++) no += I.foe[i].name == r8(FOE_KIND + g - 1);
        I.foe[I.nfoe].name = (uint8_t)r8(FOE_KIND + g - 1); I.foe[I.nfoe].no = (uint8_t)no; I.foe[I.nfoe].hp = (uint16_t)hp; I.foe[I.nfoe++].hpm = (uint16_t)m;
    }
}
int info_poll(void) {
    static uint32_t last; uint32_t h = 2166136261u; int c = 0;
    if (!field_loaded()) { c = I.ok; I.ok = 0; M.key = 0; M.ok = 0; M.load = 0; return c; }
    int n = 0; I.battle = in_battle();
    for (unsigned k = 0; k < 8 && n < 6; k++) {
        unsigned o = r32(PARTY + k * 8 + 2), a = o + 0xD0; int twice = 0;
        if (r8(PARTY + k * 8) != 1 || o < PERSON || o > PERSON + 7 * 0x154) continue;
        unsigned id = r8(a), hpm = r16(a + 4);
        if (!id || id > 15 || !hpm || hpm > 9999) continue;        // Ruby has no points of her own
        for (int i = 0; i < n; i++) twice |= I.who[i].id == id;    // a battle has its own copy, which comes first in the list
        if (twice) continue;
        Who *w = &I.who[n++];
        w->id = (uint8_t)id; w->level = (uint8_t)r8(a + 1); w->hp = (uint16_t)r16(a + 2); w->hpm = (uint16_t)hpm; w->mp = (uint16_t)r16(a + 6); w->mpm = (uint16_t)r16(a + 8);
        w->exp = r32(a + 0x12);
        for (unsigned i = 0; i < 16; i++) w->magic[i] = (uint8_t)r8(a + 0x16 + i);
        for (unsigned i = 0; i < 6; i++) w->gear[i] = (uint8_t)r8(o + 0x116 + i);
        for (unsigned i = 0; i < 12; i++) w->item[i] = (uint8_t)r8(o + 0x11C + i);
    }
    if (n) I.n = n;                                                // between two places the party is gone for a moment: keep the last look
    if (!I.n) return 0;
    I.silver = r32(0x2EFFA); I.magexp = r32(0x2EFF4);
    for (unsigned i = 0; i < 72; i++) I.bag[i] = (uint8_t)r8(0x2EE6C + i);
    if (I.battle) foes_poll(); else {
        I.nfoe = 0;
        int gone = M.map == r16(0x2E6B8) && !r32(PERSON + 0x4E) && !r32(PERSON + 0x52);   // a battle begins, and its background is loaded like a map: keep ours
        unsigned x = r16(PERSON + 0x4E), y = r16(PERSON + 0x52);
        if (!gone) {
            if (M.ok && !M.load && (abs((int)x - I.x) > 200 || abs((int)y - I.y) > 200)) M.key = 0;      // a saved moment was loaded
            c |= map_poll();
        }
        if (!gone && (!M.load || !M.ok)) {                         // on the way to the next place the last picture stays
        I.x = (uint16_t)x; I.y = (uint16_t)y; I.ndot = 0;
        for (unsigned k = 0, a = PEOPLE; k < 24; k++, a += 0xF8) if (r8(a) == 1) { dots[I.ndot].x = (uint16_t)r16(a + 0x4E); dots[I.ndot++].y = (uint16_t)r16(a + 0x52); }
        }
    }
    c |= data_poll();
    I.ok = 1;
    Dot at = { I.x, I.y }; I.x &= 0xFFFC; I.y &= 0xFFFC;           // smaller steps than this do not show
    for (const uint8_t *p = (const uint8_t *)&I; p < (const uint8_t *)(&I + 1); p++) h = (h ^ *p) * 16777619u;
    I.x = at.x; I.y = at.y;
    for (unsigned a = 0x2EECC; a < 0x2EFAC; a += 4) h = (h ^ r32(a)) * 16777619u;    // the story flags: the guide goes on
    if (U.page == 0) for (int k = 0; k < I.ndot; k++) h = (h ^ (dots[k].x & 0xFFFCu) ^ (uint32_t)(dots[k].y & 0xFFFC) << 16) * 16777619u;
    if (h != last) { last = h; c = 1; }
    return c;
}

// ---------------------------------------------------------------- drawing
const int info_pages = 2;
const char *const info_tab[] = { "Map", "Items" };
#define WHITE RPG_WHITE
#define GREY  RPG_GREY
#define GOLD  RPG_YELLOW
static const char *const who_name[16] = { "", "Hiro", "Ruby", "Lucia", "Gwyn", "Ronfar", "Jean", "Lemina", "Lucia", "Leo", "Jean", "Nall", "Hiro", "Mystere", "Ghaleon", "" };
static const char *text_at(unsigned off, int n, unsigned end) {            // entry n of a list of texts in IDATA.BIN
    const uint8_t *p = D.text + (off - TEXT_SEC * 2048), *e = D.text + (end - TEXT_SEC * 2048);
    while (n-- > 0 && p < e) p += strlen((const char *)p) + 1;
    return p < e ? (const char *)p : "";
}
static char *name_of(unsigned off, unsigned end, int n, char *out, int all) {    // numbers count from 1; all: a sentence, only its first letter stays big
    int k = 0, cap = 1;
    out[0] = 0;
    if (!n) return out;
    if (!D.ok) { snprintf(out, 32, "No. %d", n); return out; }
    for (const char *p = text_at(off, n - 1, end); *p && k < 30; p++) {
        if (*p < 32 || (*p == ' ' && (!k || p[1] == ' ' || !p[1]))) continue;
        out[k++] = (char)(cap ? toupper((unsigned char)*p) : tolower((unsigned char)*p));
        if (all) { if (isalnum((unsigned char)*p)) cap = 0; } else cap = !isalpha((unsigned char)*p) && *p != '\'';
    }
    out[k] = 0;
    char *of = strstr(out, " Of "); if (of) of[1] = 'o';
    if (all) for (int i = 0; i + 1 < k; i++) if ((out[i] == 'h' || out[i] == 'm') && out[i + 1] == 'p' && (!i || out[i - 1] == ' ') && !isalpha((unsigned char)out[i + 2])) { out[i] = (char)toupper(out[i]); out[i + 1] = 'P'; }
    return out;
}
#define ITEM(n, s)  name_of(F_ITEM, F_MAGIC, n, s, 0)
#define MAGIC(n, s) name_of(F_MAGIC, F_END, n, s, 0)
#define ABOUT(n, s) name_of(F_ITMTXT, 0x18458, n, s, 1)
static void fit(int x, int y, char *s, int w) {                            // cut to w pixels
    size_t n = strlen(s); int cut = 0;
    while (n && ui_text_w(&font_11, s) > w - cut * 4) { s[--n] = 0; if (n && s[n - 1] == ' ') s[--n] = 0; cut = 1; }
    if (cut) strcpy(s + n, ".");
    ui_text(&font_11, x, y, s, WHITE);
}
static void draw_people(void) {
    RpgMember m[5]; int n = I.n < 5 ? I.n : 5;
    for (int i = 0; i < n; i++) {
        const Who *w = &I.who[i];
        m[i] = (RpgMember){ who_name[w->id], w->level, w->hp, w->hpm, w->mp, w->mpm, w->hp ? NULL : "Down", D.ok ? face[w->id - 1] : NULL, 48, 48 };
    }
    rpg_party(m, n);
}
static void draw_foes(void) {
    RpgEnemy e[5]; char s[5][32], t[32];
    for (int i = 0; i < I.nfoe; i++) {
        int same = 0; for (int k = 0; k < I.nfoe; k++) same += I.foe[k].name == I.foe[i].name;
        name_of(F_FOE, F_FOE + 0x1000, I.foe[i].name + 1, t, 0);
        if (same > 1) snprintf(s[i], sizeof s[i], "%.26s %d", D.ok ? t : "Enemy", I.foe[i].no); else snprintf(s[i], sizeof s[i], "%s", D.ok ? t : "Enemy");
        e[i] = (RpgEnemy){ s[i], I.foe[i].hp, I.foe[i].hpm };
    }
    rpg_enemies(e, I.nfoe);
}
static int more;                                                           // second page about a person: magic
static void draw_person(const Who *w) {                                    // in the place of the map
    char s[48]; int k = 0;
    ui_box(0, RPG_MY, RPG_MW, RPG_MH_FULL);
    ui_text(&font_14, 7, 20, who_name[w->id], WHITE); snprintf(s, sizeof s, "Exp %lu", (unsigned long)w->exp); ui_text_r(&font_11, 194, 22, s, GREY);
    if (more) {
        ui_text(&font_11, 7, 40, "Magic", GOLD); snprintf(s, sizeof s, "Magic exp %lu", (unsigned long)I.magexp); ui_text_r(&font_11, 194, 40, s, GREY);
        for (int i = 0; i < 16; i++) if (w->magic[i]) { fit(7 + k / 8 * 97, 56 + 15 * (k % 8), MAGIC(w->magic[i], s), 92); k++; }
        if (!k) ui_text(&font_11, 7, 56, "None yet", GREY);
    } else {
        ui_text(&font_11, 7, 40, "Wears", GOLD); ui_text(&font_11, 104, 40, "Carries", GOLD);
        for (int i = 0; i < 6; i++) if (w->gear[i]) fit(7, 56 + 15 * k++, ITEM(w->gear[i], s), 92);
        k = 0;
        for (int i = 0; i < 12; i++) if (w->item[i]) {
            int m = 0, seen = 0; for (int j = 0; j < 12; j++) if (w->item[j] == w->item[i]) { m++; seen |= j < i; }
            if (seen || k >= 9) continue;
            fit(104, 56 + 15 * k, ITEM(w->item[i], s), m > 1 ? 70 : 90);
            if (m > 1) { snprintf(s, sizeof s, "x%d", m); ui_text_r(&font_11, 194, 56 + 15 * k, s, GOLD); }
            k++;
        }
    }
    ui_text_c(&font_11, RPG_MW / 2, 197, more ? "Touch to go back" : "Touch for magic", GREY);
}
#define PER_PAGE 20
static uint8_t shown[72]; static int nshown, ipage;                        // what the items page lists, for touching
static void draw_items(void) {
    char s[80], t[48]; int used = 0; nshown = 0;
    for (int i = 0; i < 72; i++) { int seen = !I.bag[i]; used += I.bag[i] != 0; for (int j = 0; j < i; j++) seen |= I.bag[j] == I.bag[i]; if (!seen) shown[nshown++] = I.bag[i]; }
    int pages = (nshown + PER_PAGE - 1) / PER_PAGE;
    if (ipage >= pages) ipage = 0;
    ui_box(0, RPG_MY, 320, RPG_MH_FULL);
    for (int k = ipage * PER_PAGE; k < nshown && k < ipage * PER_PAGE + PER_PAGE; k++) {
        int n = 0, x = 8 + k % PER_PAGE / 10 * 156, y = RPG_MY + 2 + k % 10 * 17;
        for (int j = 0; j < 72; j++) n += I.bag[j] == shown[k];
        if (k == isel) ui_rect(x - 4, y, 152, 17, UI_PICK);
        ITEM(shown[k], t); const Font *f = ui_text_w(&font_14, t) <= 122 ? &font_14 : &font_11;
        ui_text(f, x, y + (f == &font_11) * 2, t, WHITE);
        if (n > 1) { snprintf(s, sizeof s, "%d", n); ui_text_r(&font_14, x + 146, y, s, GOLD); }
    }
    if (!nshown) ui_text_c(&font_14, 160, 104, "Ruby carries nothing yet", GREY);
    if (isel >= 0 && isel < nshown) ui_text_c(&font_11, 160, 197, ABOUT(shown[isel], t), GOLD);
    else if (pages > 1) { snprintf(s, sizeof s, "%d of 72. Page %d of %d, tap here for more", used, ipage + 1, pages); ui_text_c(&font_11, 160, 197, s, GREY); }
    else if (nshown) ui_text_c(&font_11, 160, 197, "Touch an item to read about it", GREY);
}
static void walls(uint8_t *to, int own_a) {                        // where Hiro can stand, in steps of 8 map points; he is two steps wide
    // the four quarters of a cell for each of the 32 kinds: upper left, upper right, lower left, lower right; 1 = free (the table at 1F0C6; pieces of a slope in which one can only slide along it count as closed)
    static const uint8_t quarter[32] = { 15, 12, 3, 10, 5, 14, 11, 7, 13, 8, 2, 1, 4, 0, 0, 0, 0, 0, 14, 11, 7, 13, 9, 6 };
    const uint8_t *m = own_a ? M.a : M.b, *o = own_a ? M.b : M.a; int w = own_a ? M.cols : M.bcols, h = own_a ? M.rows : M.brows, ow = own_a ? M.bcols : M.cols, oh = own_a ? M.brows : M.rows;
    int flying = r8(0x2EECC + (0xA9 >> 3)) >> 1 & 1, bridges = r8(0x2E7C2) || flying;
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        int k = m[(y * w + x) * 2] >> 3, b = bridges && y < oh && x < ow ? o[(y * ow + x) * 2] >> 3 : 0;
        if (b >= 28 ? flying : b >= 16) k = b >= 30 ? 17 : 0;
        uint8_t *t = to + y * w * 4 + x * 2; int f = quarter[k];
        t[0] = !(f & 1); t[1] = !(f & 2); t[w * 2] = !(f & 4); t[w * 2 + 1] = !(f & 8);
    }
    for (int i = 0, W = w * 2; i < W * h * 2; i++) to[i] = to[i] || i % W == W - 1 || to[i + 1];
}
static const Way *guide(void) {                                     // where to go; looks at the walls again when the map has changed
    static uint8_t wall[CELLS * 2], fresh[CELLS * 2]; static unsigned rev, shape; static int known; static const Way *last;
    if (M.load && M.ok && last) return last;
    int side = C.prg[0x2E482] >> 7, w = side ? M.cols : M.bcols, h = side ? M.rows : M.brows;
    unsigned now = M.changed * 4 + (unsigned)side * 2 + (r8(0x2EECC + (0xA9 >> 3)) >> 1 & 1);
    if (!M.ok || w * h < 1) return (last = 0, way_now(0, 0, 0, I.x, I.y, known = 0));
    if (!known || shape != now) {
        size_t n = (size_t)(w * h) * 4;
        walls(fresh, side); if (!known || memcmp(wall, fresh, n)) { memcpy(wall, fresh, n); rev++; }
        known = 1; shape = now;
    }
    return last = way_now(wall, h * 2, w * 2, I.x, I.y, rev);
}
static void draw_map(void) {
    const Way *g = guide(); int H = g->what[0] ? RPG_MH : RPG_MH_FULL;
    rpg_next(g->what, g->where); rpg_area(H);
    if (!M.ok) { ui_text_c(&font_11, RPG_MW / 2, 100, "The map appears after this scene", GREY); return; }
    // The biggest size that shows the whole place, but blocks at least 4 pixels wide. A touch: closer, or all of a big place.
    int W2 = M.c1 - M.c0, H2 = M.r1 - M.r0, fit = 0;
    while (fit < SIZES - 1 && (W2 * size_of[fit] > RPG_MW + size_of[fit] || H2 * size_of[fit] > H + size_of[fit])) fit++;
    int k = fit > 4 ? zoom ? fit : 4 : !zoom ? fit : fit > 2 ? fit - 2 : 0, S = size_of[k];
    int w = W2 * S, h = H2 * S;
    int ox = (I.x - M.c0 * 16) * S / 16 - RPG_MW / 2, oy = (I.y - 8 - M.r0 * 16) * S / 16 - H / 2;
    if (ox > w - RPG_MW) ox = w - RPG_MW;
    if (ox < 0 || w <= RPG_MW) ox = w < RPG_MW ? -((RPG_MW - w) / 2) : 0;
    if (oy > h - H) oy = h - H;
    if (oy < 0 || h <= H) oy = h < H ? -((H - h) / 2) : 0;
    const uint16_t (*pic)[PICS] = (const uint16_t (*)[PICS])M.set[M.cur].c; const uint8_t (*cov)[PICS] = (const uint8_t (*)[PICS])M.set[M.cur].al;
    for (int y = oy < 0 ? -oy : 0; y < H && y + oy < h; y++) {
        int my = y + oy, r = my / S + M.r0, part = my % S; uint16_t *to = ui_fb[RPG_MY + y];
        const uint8_t *ra = M.a + r * M.cols * 2, *rb = r < M.brows ? M.b + r * M.bcols * 2 : 0;
        for (int x = ox < 0 ? -ox : 0; x < RPG_MW; ) {
            int mx = x + ox; if (mx >= w) break;
            int c = mx / S + M.c0; unsigned va = p16(ra + c * 2), vb = rb && c < M.bcols ? p16(rb + c * 2) : 0; int back = rb && c < M.bcols;
            int la = pic_at[k] + (va & 2 ? S - 1 - part : part) * S, lb = pic_at[k] + (vb & 2 ? S - 1 - part : part) * S;
            const uint16_t *pa = pic[va >> 2 & 511] + la, *pb = pic[vb >> 2 & 511] + lb; const uint8_t *al = cov[va >> 2 & 511] + la;
            int fa = va & 1 ? S - 1 : 0, fb = vb & 1 ? S - 1 : 0;           // S - 1 - q when it is mirrored
            for (int q = mx % S; q < S && x < RPG_MW; q++, x++) {
                int qa = fa ? fa - q : q, qb = fb ? fb - q : q; unsigned v = blend(back ? pb[qb] : 0, pa[qa], al[qa]);
                if (v) to[x] = (uint16_t)(M.light5[v >> 11] << 11 | M.light6[v >> 5 & 63] << 5 | M.light5[v & 31]);        // black: the area's own dark blue
            }
        }
    }
#define SX(X) (((X) - M.c0 * 16) * S / 16 - ox)
#define SY(Y) (RPG_MY + ((Y) - 8 - M.r0 * 16) * S / 16 - oy)
    for (int i = 0; i < I.ndot && S >= 6; i++) {                             // people and things; on a small map they would only be in the way
        if (dots[i].x < M.c0 * 16 || dots[i].x >= M.c1 * 16 || dots[i].y < M.r0 * 16 || dots[i].y >= M.r1 * 16 + 8) continue;
        int px = SX(dots[i].x), py = SY(dots[i].y);
        for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) if (x * x + y * y <= 5) rpg_mpix(px + x, py + y, x * x + y * y <= 1 ? RGB(150, 225, 255) : RGB(16, 44, 84));
    }
    rpg_you(SX(I.x), SY(I.y));
    if (g->sure && g->row >= 0) rpg_goal(SX(g->col * 8 + 12), SY(g->row * 8 + 12));
}
void info_draw(int page) {
    char s[32];
    ui_background();
    if (!I.ok) { ui_text_c(&font_14, 160, 90, info_tab[page], GOLD); ui_text_c(&font_11, 160, 112, "This page fills in once the adventure begins.", GREY); return; }
    snprintf(s, sizeof s, "%lu silver", (unsigned long)I.silver); rpg_title(page == 1 ? "Ruby's bag" : I.battle ? "Battle" : I.place[0] ? I.place : "Lunar", s);
    if (page == 1) { draw_items(); return; }
    draw_people();
    static int fight; if (I.battle && !fight) sel = -1;                    // the enemies come first
    fight = I.battle;
    if (sel >= I.n) sel = -1;
    if (sel >= 0) draw_person(&I.who[sel]); else if (I.battle) draw_foes(); else draw_map();
}
int info_touch(int page, int x, int y) {
    if (!I.ok || y < RPG_MY) return 0;
    if (page == 1) {
        int k = ipage * PER_PAGE + (x >= 160) * 10 + (y - RPG_MY - 2) / 17;
        if (y >= 190) { ipage++; isel = -1; } else isel = k >= nshown || k == isel ? -1 : k;
        return 1;
    }
    int k = rpg_party_at(x, y, I.n);
    if (k >= 0) { sel = k == sel ? -1 : k; more = 0; return 1; }
    if (x >= RPG_MW) return 0;
    if (sel >= 0) { if (more) sel = -1; more = !more && sel >= 0; return 1; }
    if (I.battle) return 0;
    zoom ^= 1; return 1;
}
