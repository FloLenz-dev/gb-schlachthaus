/* SCHLACHTHAUS sound driver (small, hand-rolled). */
#include <gb/gb.h>
#include <rand.h>
#include "sound.h"

#define NF(f) (2048 - 131072 / (f))
static uint8_t noise_t;            /* frames CH4 is busy with an SFX */
static uint8_t scream_t, ch1_t;
static uint8_t drone_p, drone_w;   /* drone base pitch, wobble phase */
static uint16_t drone_f;
static uint8_t mb_on, mb_pos, mb_wait, mb_t;
uint8_t mb_warp;                   /* how out of tune the music box is (0 = clean) */
static uint16_t mb_f;
static const uint16_t *mb_song_p;
static const int8_t mvib[8] = {0, 2, 3, 2, 0, -2, -3, -2};
static uint8_t heart2;             /* frames until the 'dub' */

static const uint8_t wave[16] = {0xFE,0xDC,0xBA,0x98,0x9A,0xBC,0x76,0x54,0x32,0x10,0x01,0x23,0x89,0x45,0x67,0x10};
/* music box lullaby: {freq reg, frames}; 0 freq = rest; ends with 0,0 */
static const uint16_t mb_song[] = {
    NF(659),16, NF(784),16, NF(988),16, NF(932),24, 0,8,
    NF(659),16, NF(784),16, NF(740),16, NF(622),24, 0,8,
    NF(659),12, NF(784),12, NF(988),12, NF(1047),12, NF(988),12, NF(932),12, NF(784),12, NF(740),12,
    NF(659),32, NF(622),16, NF(659),48, 0,40,
    NF(494),16, NF(523),16, NF(494),16, NF(466),48, 0,48,
    0,0};
/* "Alle meine Entchen" in minor, as a broken music box */
static const uint16_t mb_entchen[] = {
    NF(523),18, NF(587),18, NF(622),18, NF(698),18, NF(784),36, NF(784),36,
    NF(831),18, NF(831),18, NF(831),18, NF(831),18, NF(784),60, 0,12,
    NF(831),18, NF(831),18, NF(831),18, NF(831),18, NF(784),60, 0,12,
    NF(698),18, NF(698),18, NF(698),18, NF(698),18, NF(622),36, NF(622),36,
    NF(587),18, NF(587),18, NF(587),18, NF(587),18, NF(523),72, 0,90,
    NF(523),24, NF(494),24, NF(466),96, 0,120,
    0,0};

void snd_init(void) {
    uint8_t i;
    NR52_REG = 0x80; NR50_REG = 0x77; NR51_REG = 0xFF;
    NR30_REG = 0;
    for (i = 0; i < 16; i++) ((volatile uint8_t *)0xFF30)[i] = wave[i];
    snd_silence();
}

void snd_silence(void) {
    NR12_REG = 0; NR14_REG = 0x80; NR22_REG = 0; NR24_REG = 0x80;
    NR30_REG = 0; NR42_REG = 0; NR44_REG = 0x80;
    drone_p = 0; mb_on = 0; scream_t = 0; noise_t = 0; ch1_t = 0; heart2 = 0;
}

void drone_on(uint8_t p) {
    drone_p = p;
    if (!p) { NR30_REG = 0; return; }
    drone_f = 2048 - 800 + ((uint16_t)p << 2);
    NR30_REG = 0x80; NR31_REG = 0; NR32_REG = 0x40;
    NR33_REG = (uint8_t)drone_f; NR34_REG = 0x80 | (drone_f >> 8);
}

/* 0 off, 1 title lullaby, 2 in-game (Entchen, detuned by mb_warp), 3 ending (lullaby, slow + warped) */
void musicbox(uint8_t mode) {
    if (mode == mb_on) return;
    mb_on = mode; mb_pos = 0; mb_wait = 0;
    mb_song_p = mode == 2 ? mb_entchen : mb_song;
    if (!mode) { NR22_REG = 0; NR24_REG = 0x80; }
}

static void ch1(uint8_t sweep, uint8_t duty, uint8_t env, uint16_t f, uint8_t t) {
    NR10_REG = sweep; NR11_REG = duty; NR12_REG = env;
    NR13_REG = (uint8_t)f; NR14_REG = 0x80 | (f >> 8);
    ch1_t = t;
}
static void noise(uint8_t env, uint8_t poly, uint8_t t) {
    NR42_REG = env; NR43_REG = poly; NR41_REG = 0; NR44_REG = 0x80;
    noise_t = t;
}

void sfx_heart(uint8_t strong) {
    if (ch1_t) return;
    ch1(0x00, 0x80, strong ? 0xF2 : 0xA2, 40, 0);
    heart2 = 9;
}
void sfx_step(uint8_t vol) {
    if (noise_t) return;
    noise((vol << 4) | 0x02, 0x67, 4);
}
void sfx_chop(void) {
    noise(0xF3, 0x21, 20);
    ch1(0x1F, 0x00, 0xF3, 1900, 18);
}
void sfx_scream(void) { scream_t = 90; noise(0xF0, 0x10, 95); ch1(0x00, 0x40, 0xF0, 1750, 95); }
void sfx_squelch(void) { if (noise_t) return; noise(0x92, 0x50 | (DIV_REG & 7), 6); }
void sfx_click(void) { if (noise_t) return; noise(0x41, 0x01, 2); }
void sfx_key(void) { ch1(0x00, 0x80, 0xC3, NF(1047), 12); NR22_REG = 0; }
void sfx_alert(void) {
    ch1(0x14, 0x80, 0xF5, 1580, 34);   /* rising pig squeal */
    NR21_REG = 0xC0; NR22_REG = 0xF4; NR23_REG = (uint8_t)NF(1397); NR24_REG = 0x80 | (NF(1397) >> 8);
    noise(0xF4, 0x34, 30);
}
void sfx_door(void) { ch1(0x2E, 0x80, 0xF5, 700, 40); noise(0xA4, 0x45, 30); }
void sfx_crackle(void) { noise(0xB1, 0x08, 6); }
void sfx_whisper(void) { if (noise_t) return; noise(0x1E, 0x0A, 40); }

void snd_update(void) {
    if (noise_t) noise_t--;
    if (ch1_t) ch1_t--;
    if (heart2 && !--heart2 && !ch1_t) ch1(0x00, 0x80, 0x82, 30, 0);
    if (scream_t) {          /* warbling, falling scream */
        uint16_t f;
        scream_t--;
        NR43_REG = 0x10 | ((scream_t >> 3) & 7);
        f = 1600 + ((uint16_t)scream_t << 1) + ((scream_t & 4) ? 24 : 0);
        NR13_REG = (uint8_t)f; NR14_REG = f >> 8;
        if (scream_t == 1) { NR42_REG = 0; NR44_REG = 0x80; NR12_REG = 0; NR14_REG = 0x80; }
    }
    if (drone_p) {           /* slow beating wobble */
        uint16_t f;
        drone_w++;
        f = drone_f + ((drone_w & 0x40) ? ((drone_w >> 3) & 7) : (7 - ((drone_w >> 3) & 7)));
        NR33_REG = (uint8_t)f; NR34_REG = f >> 8;
    }
    if (mb_on) {
        mb_t++;
        if (mb_wait) {
            mb_wait--;
            if (mb_on >= 2 && mb_f && mb_warp) {     /* seasick vibrato */
                uint16_t f = mb_f + (int8_t)(mvib[(mb_t >> 2) & 7] * (int8_t)mb_warp / 2);
                NR23_REG = (uint8_t)f; NR24_REG = f >> 8;
            }
        } else {
            uint16_t f = mb_song_p[mb_pos * 2];
            uint8_t d = (uint8_t)mb_song_p[mb_pos * 2 + 1];
            if (!d) { mb_pos = 0; f = mb_song_p[0]; d = (uint8_t)mb_song_p[1]; }
            mb_pos++;
            if (mb_on == 3) d = d * 2;
            if (mb_on >= 2 && f) {
                f += (int8_t)((rand() & 7) - 3) * (int8_t)mb_warp / 2;      /* sour notes */
                if (mb_warp > 2 && (rand() & 7) == 0) f = 0;                  /* missing teeth */
                if ((rand() & 15) == 0) d += 10;                              /* the spring hesitates */
            }
            mb_wait = d - 1;
            mb_f = f;
            if (f) { NR21_REG = 0x80; NR22_REG = mb_on == 1 ? 0x93 : 0x73; NR23_REG = (uint8_t)f; NR24_REG = 0x80 | (f >> 8); }
        }
    }
}
