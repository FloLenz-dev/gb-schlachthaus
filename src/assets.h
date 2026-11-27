#ifndef ASSETS_H
#define ASSETS_H
#include <stdint.h>
#define NLEVELS 5
#define BG_COUNT 172
#define T_SPACE 0
#define T_FLOOR 47
#define T_FLOOR2 48
#define T_BLOOD1 49
#define T_BLOOD2 50
#define T_DRAIN 51
#define T_GUTS 52
#define T_REMAINS 53
#define T_DOOR_OPEN 54
#define T_WHITE 55
#define T_DRIP 56
#define T_HEART 57
#define T_HEART2 58
#define T_KEYI 59
#define T_BARF 60
#define T_BARE 61
#define T_WALL 62
#define T_WALLH 63
#define T_HOOK 64
#define T_CORPSE 65
#define T_CORPSE_OPEN 66
#define T_LOCKER 67
#define T_DOOR 68
#define T_SKULL 69
#define T_TABLE 70
#define T_CAGE 71
#define T_FIRST_SOLID 62
#define FACE_FIRST 72
#define TK_KEY 255
#define SPR_BASE 200
#define SPR_COUNT 28
#define S_P_DOWN1 200
#define S_P_DOWN2 202
#define S_P_UP1 204
#define S_P_UP2 206
#define S_P_SIDE1 208
#define S_P_SIDE2 210
#define S_B_WALK1 212
#define S_B_WALK2 216
#define S_B_CHOP 220
#define S_CHUNK 224
#define S_EYES 226
extern const uint8_t bg_tiles[];
extern const uint8_t spr_tiles[];
extern const uint8_t head_tiles[];
extern const uint8_t scene_keyhole[];
extern const uint8_t scene_hooks[];
extern const uint8_t scene_dinner[];
extern const uint8_t level_maps[NLEVELS][320];
extern const uint8_t level_info[NLEVELS][5];
extern const uint8_t ascii_tile[64];
#endif
