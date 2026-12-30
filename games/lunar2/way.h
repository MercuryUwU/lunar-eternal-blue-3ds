// Lunar: Eternal Blue - where to go next: the story step from the game's own flags, the way there from guide_data.c
#pragma once
#include "guide.h"
typedef struct {
    const char *what, *where;              // "" when the story is over
    int how, row, col;                     // GUIDE_...; the spot to mark on this map (row -1: none)
    int sure;                              // there is a walk to it; without one only the words are shown
} Way;
#define SPOT(v) (((v) - 8) >> 3)             // places are counted in steps of 8 map points
// blocked: one byte a spot (0 = free), rows x cols, may be NULL while the map is not known yet; x, y: the player in map points
const Way *way_now(const uint8_t *blocked, int rows, int cols, int x, int y, unsigned changed);
