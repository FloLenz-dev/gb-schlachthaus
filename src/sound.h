#ifndef SOUND_H
#define SOUND_H
#include <stdint.h>
/* SCHLACHTHAUS sound: CH1 heartbeat/stabs, CH2 music box, CH3 drone, CH4 noise (steps, gore) */
void snd_init(void);
void snd_update(void);          /* VBL interrupt */
void snd_silence(void);
void drone_on(uint8_t pitch);   /* 0 = off */
void musicbox(uint8_t mode);    /* 0 off, 1 title, 2 in-game (warped), 3 ending */
extern uint8_t mb_warp;
void sfx_heart(uint8_t strong);
void sfx_step(uint8_t vol);     /* butcher footstep, vol 1..15 */
void sfx_chop(void);
void sfx_scream(void);
void sfx_squelch(void);
void sfx_click(void);
void sfx_key(void);
void sfx_alert(void);
void sfx_door(void);
void sfx_crackle(void);
void sfx_whisper(void);
#endif
