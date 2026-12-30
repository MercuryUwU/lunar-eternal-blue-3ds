// Tables for the "NEXT" guide of Lunar: Eternal Blue; guide/make.py writes guide_data.c
#pragma once
#include <stdint.h>
enum { EB_NOT = 0x8000, EB_BOARD = 0x7001, EB_HELM = 0x7002, EB_FLY = 0xA9 };   // conditions of an exit: a story flag, or one of these
// places are in steps of 8 map points: row r, column c is x = c * 8 + 8, y = r * 8 + 8
typedef struct { uint16_t from, to; int16_t r0, c0, r1, c1; uint16_t cond, ncond; } EbExit;
typedef struct { uint16_t node, map; int16_t row, col; uint16_t who; } EbGoal;  // map: index into eb_map; row -1: just go there; who: number of the person's talk, 0 = a fixed place
typedef struct { uint16_t flag; uint8_t any; uint16_t goal; uint8_t ngoal; const char *what, *where; } EbStep;   // any: part of a group without order
extern const uint16_t eb_map[], eb_node[], eb_cond[]; extern const EbExit eb_exit[]; extern const EbGoal eb_goal[]; extern const EbStep eb_step[];
extern const int eb_maps, eb_air, eb_nodes, eb_exits, eb_steps;
