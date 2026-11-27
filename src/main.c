/* SCHLACHTHAUS - survival horror for the Game Boy (DMG).
 * Dark single-screen rooms, a flashlight radius, a pig-masked butcher that hunts you
 * (incremental BFS over the room), corpses to search for keys, lockers to hide in. */
#include <gb/gb.h>
#include <stdint.h>
#include <string.h>
#include <rand.h>
#include "assets.h"
#include "sound.h"

#define W 20
#define H 16
#define N (W * H)
#define WANDER 0
#define HUNT 1
#define SEARCH_T 56
#define STAM_MAX 120
#ifndef BFS_BUDGET
#define BFS_BUDGET 40
#endif

uint8_t frame, cur_level, px, py, bx, by, bstate, hidden, keys, deaths, lag, wounded;
uint8_t keys_need, R2, R2base, hunt_spd;
uint16_t door_i;
uint8_t map[N], walk[N], vis[N], haskey[N];
static uint8_t distA[N], distB[N];
static uint8_t *dcur, *dnx;
static uint16_t bq[N], qh, qt, root_cur, root_nx, wtarget;
uint8_t joy, joyp, pdir, pmoving, ptx, pty, stamina, running, searching, search_t;
static uint16_t search_i;
uint8_t btx, bty;
static uint8_t hide_seen, bflip, banim, bstuck, alert_cd, heart_t, heart_big;
static uint16_t bacc;
static uint8_t flick_on, batt_on, msg_t, hud_bar, md;
static uint16_t flick_t, batt_t, scare_t, ltime;
static uint8_t scare_done, killed_seen, fake, taunt_t, bstun, murder_t;
static uint16_t murder_at;
static uint8_t dragging, scare_alt;
static const char *const wmono[4] = {"MEINE HAND...", "ES HOERT NICHT AUF.", "SO VIEL BLUT.", "MIR IST SO KALT."};
static const char *const moans[4] = {"ER ZUCKT NOCH.", "HILF MIR... BITTE...", "ES STOEHNT LEISE.", "TOETE MICH."};
static uint16_t remains[NLEVELS][6];      /* where you died before: your remains stay there */
static uint8_t nremains[NLEVELS];
static const char *const hallu[4] = {"DREH DICH NICHT UM.", "ER IST HINTER DIR.", "HOERST DU DAS?", "DU BLUTEST."};
static const char *const taunts[8] = {
    "KOMM ZU PAPA.", "ICH RIECHE DICH.", "SCHWEINCHEN...", "ICH HAB HUNGER.",
    "LAUF, FLEISCH. LAUF.", "DU BIST SO WEICH.", "NUR EIN SCHNITT...", "BLEIB STEHEN."};

static const uint8_t r2tab[NLEVELS] = {14, 14, 12, 11, 10};
static const uint8_t spdtab[NLEVELS] = {118, 130, 142, 152, 162};
static const uint8_t sq[10] = {0, 1, 4, 9, 16, 25, 36, 49, 64, 81};

/* ------------------------------------------------------------ helpers */
static uint8_t ad(uint8_t a, uint8_t b) { return a > b ? a - b : b - a; }
static void wait_frames(uint8_t n) { while (n--) wait_vbl_done(); }
static void read_joy(void) { uint8_t j = joypad(); joyp = j & ~joy; joy = j; }
static uint8_t tile_of(char c) { return (c >= 32 && c < 96) ? ascii_tile[c - 32] : 0; }

static void print(uint8_t x, uint8_t y, const char *s) {
    uint8_t x0 = x;
    for (; *s; s++) {
        if (*s == '\n') { y++; x = x0; continue; }
        set_bkg_tile_xy(x++, y, tile_of(*s));
    }
}
/* typewriter; returns early (prints the rest at once) when A/START is pressed */
static void type(uint8_t x, uint8_t y, const char *s) {
    uint8_t x0 = x, fast = 0;
    for (; *s; s++) {
        if (*s == '\n') { y++; x = x0; if (!fast) wait_frames(6); continue; }
        set_bkg_tile_xy(x++, y, tile_of(*s));
        if (!fast) {
            if (*s != ' ') sfx_click();
            wait_frames(3);
            read_joy();
            if (joyp & (J_A | J_START)) fast = 1;
        }
    }
}
static void cls(void) { fill_bkg_rect(0, 0, 20, 18, 0); }
static void wait_button(void) {
    do { wait_vbl_done(); read_joy(); } while (joy);
    do { wait_vbl_done(); read_joy(); } while (!(joyp & (J_A | J_START)));
}
static uint8_t wait_or_button(uint8_t n) {
    while (n--) { wait_vbl_done(); read_joy(); if (joyp & (J_A | J_START)) return 1; }
    return 0;
}
static void fade_out(void) {
    BGP_REG = 0xF9; wait_frames(6); BGP_REG = 0xFE; wait_frames(6); BGP_REG = 0xFF; wait_frames(8);
}
static void hide_all_sprites(void) { uint8_t i; for (i = 0; i < 12; i++) move_sprite(i, 0, 0); }

static void draw_face(uint8_t x, uint8_t y, uint8_t win) {
    uint8_t row[10], ty, tx;
    for (ty = 0; ty < 10; ty++) {
        for (tx = 0; tx < 10; tx++) row[tx] = FACE_FIRST + ty * 10 + tx;
        if (win) set_win_tiles(x, y + ty, 10, 1, row); else set_bkg_tiles(x, y + ty, 10, 1, row);
    }
}

/* ------------------------------------------------------------ HUD (window rows 0-1) */
static void msg(const char *s) {
    uint8_t x = 0;
    for (; *s && x < 20; s++) set_win_tile_xy(x++, 1, tile_of(*s));
    for (; x < 20; x++) set_win_tile_xy(x, 1, 0);
    msg_t = 150;
}
static void hud_keys(void) {
    set_win_tile_xy(3, 0, ascii_tile['0' - 32 + keys]);
    set_win_tile_xy(4, 0, tile_of('/'));
    set_win_tile_xy(5, 0, ascii_tile['0' - 32 + keys_need]);
}
static void hud_stamina(void) {
    uint8_t b = (stamina + 19) / 20, i;
    if (b == hud_bar) return;
    hud_bar = b;
    for (i = 0; i < 6; i++) set_win_tile_xy(13 + i, 0, i < b ? T_BARF : T_BARE);
}
static void hud_init(void) {
    fill_win_rect(0, 0, 20, 18, 0);
    set_win_tile_xy(0, 0, T_HEART2);
    set_win_tile_xy(2, 0, T_KEYI);
    hud_bar = 255; hud_keys(); hud_stamina();
    draw_face(5, 5, 1);            /* jump scare image, revealed by moving the window up */
}

/* ------------------------------------------------------------ map + light */
static void set_cell(uint16_t i, uint8_t t) {
    uint8_t x = i % W, y = i / W;
    map[i] = t; walk[i] = t < T_FIRST_SOLID;
    set_bkg_tile_xy(x, y + 16, t);
    if (vis[i]) set_bkg_tile_xy(x, y, t);
}
static void update_light(void) {
    uint8_t cx = px >> 3, cy = py >> 3, x, y, x0, x1, y0, y1, want, dy2;
    uint16_t i;
    x0 = cx > 4 ? cx - 4 : 0; x1 = cx + 4 < W ? cx + 4 : W - 1;
    y0 = cy > 4 ? cy - 4 : 0; y1 = cy + 4 < H ? cy + 4 : H - 1;
    for (y = y0; y <= y1; y++) {
        dy2 = sq[ad(y, cy)];
        i = y * W + x0;
        for (x = x0; x <= x1; x++, i++) {
            want = (uint8_t)(sq[ad(x, cx)] + dy2) <= R2;
            if (want != vis[i]) { vis[i] = want; set_bkg_tile_xy(x, y, want ? map[i] : 0); }
        }
    }
}

/* ------------------------------------------------------------ butcher path finding (incremental BFS) */
static uint16_t bfs_root(void) {
    return bstate == HUNT ? (uint16_t)(py >> 3) * W + (px >> 3) : wtarget;
}
static void bfs_begin(uint16_t root) {
    memset(dnx, 255, N); dnx[root] = 0; bq[0] = root; qh = 0; qt = 1; root_nx = root;
}
static void bfs_run(uint8_t budget) {
    uint16_t i, n;
    uint8_t d, *t;
    while (budget--) {
        if (qh == qt) { t = dcur; dcur = dnx; dnx = t; root_cur = root_nx; bfs_begin(bfs_root()); return; }
        i = bq[qh++]; d = dnx[i] + 1;
        n = i - 1; if (dnx[n] == 255 && walk[n]) { dnx[n] = d; bq[qt++] = n; }
        n = i + 1; if (dnx[n] == 255 && walk[n]) { dnx[n] = d; bq[qt++] = n; }
        n = i - W; if (dnx[n] == 255 && walk[n]) { dnx[n] = d; bq[qt++] = n; }
        n = i + W; if (dnx[n] == 255 && walk[n]) { dnx[n] = d; bq[qt++] = n; }
    }
}
static void pick_wander(void) {
    uint8_t k, x, y, near = (rand() & 1) && ltime > 900;
    for (k = 0; k < 30; k++) {
        dragging = (rand() & 3) == 0;
        if (near) { x = (px >> 3) + (rand() & 7) - 4; y = (py >> 3) + (rand() & 7) - 4; }
        else { x = rand() & 31; y = rand() & 15; }
        if (x >= W || y >= H) continue;
        if (walk[y * W + x] && ad(x, bx >> 3) + ad(y, by >> 3) > 3) { wtarget = y * W + x; return; }
    }
}
static void butcher_step(void) {
    uint16_t c, n;
    uint8_t d, k;
    if (bx == btx && by == bty) {
        c = (uint16_t)(by >> 3) * W + (bx >> 3);
        d = dcur[c];
        if (d == 0 || d == 255) {
            if (bstate == WANDER && (d == 0 || ++bstuck > 60)) { bstuck = 0; pick_wander(); }
            return;
        }
        bstuck = 0;
        for (k = 0; k < 4; k++) {
            n = k == 0 ? c - 1 : k == 1 ? c + 1 : k == 2 ? c - W : c + W;
            if (dcur[n] < d && walk[n]) break;
        }
        if (k == 4) return;
        if (dragging && bstate == WANDER && (map[c] == T_FLOOR || map[c] == T_FLOOR2)) set_cell(c, T_BLOOD2);
        btx = (n % W) << 3; bty = (n / W) << 3;
        if (btx < bx) bflip = 1; else if (btx > bx) bflip = 0;
        if (md <= 10) sfx_step(15 - md);
        return;
    }
    if (bx < btx) bx++; else if (bx > btx) bx--;
    if (by < bty) by++; else if (by > bty) by--;
    banim++;
}
static void draw_butcher(uint8_t show, uint8_t tile) {
    if (!show) { move_sprite(1, 0, 0); move_sprite(2, 0, 0); return; }
    set_sprite_tile(1, tile + (bflip ? 2 : 0)); set_sprite_tile(2, tile + (bflip ? 0 : 2));
    set_sprite_prop(1, bflip ? S_FLIPX : 0); set_sprite_prop(2, bflip ? S_FLIPX : 0);
    move_sprite(1, bx + 4, by + 8); move_sprite(2, bx + 12, by + 8);
}
static void draw_player(void) {
    uint8_t t, a = pmoving ? ((px ^ py) >> 2) & 1 : 0;
    if (hidden) { move_sprite(0, 0, 0); return; }
    t = pdir == 0 ? S_P_DOWN1 : pdir == 1 ? S_P_UP1 : S_P_SIDE1;
    set_sprite_tile(0, t + (a << 1));
    set_sprite_prop(0, pdir == 2 ? S_FLIPX : 0);
    move_sprite(0, px + 8, py + 8);
}

/* ------------------------------------------------------------ level */
static void load_level(void) {
    const uint8_t *src = level_maps[cur_level];
    const uint8_t *inf = level_info[cur_level];
    uint16_t i;
    uint8_t t;
    DISPLAY_OFF;
    HIDE_WIN;
    SCY_REG = 0; SCX_REG = 0;
    keys = 0; keys_need = inf[4];
    for (i = 0; i < N; i++) {
        t = src[i]; haskey[i] = 0;
        if (t == TK_KEY) { t = T_CORPSE; haskey[i] = 1; }
        if (t == T_DOOR) door_i = i;
        map[i] = t; walk[i] = t < T_FIRST_SOLID; vis[i] = 0;
    }
    fill_bkg_rect(0, 0, 20, 18, 0);
    set_bkg_tiles(0, 16, W, H, map);
    hud_init();
    px = inf[0] << 3; py = inf[1] << 3; pdir = 0; pmoving = 0;
    bx = btx = inf[2] << 3; by = bty = inf[3] << 3; bflip = 0; bacc = 0;
    for (t = 0; t < nremains[cur_level]; t++) {
        i = remains[cur_level][t];
        if (map[i] < T_DOOR_OPEN && map[i] >= T_FLOOR) map[i] = T_REMAINS;
    }
    set_bkg_tiles(0, 16, W, H, map);
    wounded = 0; bstun = 0;
    hidden = 0; hide_seen = 0; searching = 0; stamina = STAM_MAX; running = 0;
    bstate = WANDER; alert_cd = 0; heart_t = 60; msg_t = 0;
    R2 = R2base = r2tab[cur_level]; hunt_spd = spdtab[cur_level];
    flick_t = 300 + ((uint16_t)rand() << 1); flick_on = 0;
    batt_t = 250 + ((uint16_t)rand() << 1); batt_on = 0;
    scare_t = 900 + ((uint16_t)rand() << 3); scare_done = 0;
    murder_at = 1500 + ((uint16_t)rand() << 3); murder_t = 0;
    dcur = distA; dnx = distB; ltime = 0;
    memset(dcur, 255, N);
    pick_wander();
    bfs_begin(wtarget);
    update_light();
    hide_all_sprites();
    draw_player();
    move_win(7, 128);
    SHOW_WIN; SHOW_SPRITES;
    BGP_REG = 0xE4; OBP0_REG = 0xE4; OBP1_REG = 0x00; fake = 0; taunt_t = 200;
    DISPLAY_ON;
    drone_on(10 + cur_level * 6);
    mb_warp = 1 + cur_level; musicbox(2);
    msg(cur_level == 0 ? "FINDE DIE SCHLUESSEL" : "");
}

static const char *const empty_msgs[] = {
    "NUR GEDAERME.", "NICHTS. NUR ZAEHNE.", "ES IST NOCH WARM.", "EIN AUGE. SONST NIX.",
    "ES BEWEGT SICH NOCH.", "ER LEBT. ER SCHREIT!"};

static void splatter(uint8_t n) {
    uint8_t k;
    uint16_t c;
    for (k = 0; k < n; k++) {
        c = (uint16_t)((py >> 3) + (rand() % 3) - 1) * W + (px >> 3) + (rand() % 3) - 1;
        if (walk[c] && map[c] != T_DOOR_OPEN) set_cell(c, (k & 1) ? T_BLOOD1 : T_GUTS);
    }
}
static void chop_hits(uint8_t n) {
    uint8_t f;
    draw_butcher(1, S_B_CHOP);
    while (n--) {
        wait_frames(8);
        sfx_chop(); splatter(3);
        for (f = 0; f < 12; f++) {
            SCX_REG = (f & 2) ? 3 : 253;
            BGP_REG = f < 2 ? 0x1B : 0xE4;
            wait_vbl_done();
        }
        SCX_REG = 0;
    }
}
static void jumpscare(void);
static void wound(void) {
    wounded = 1;
    drone_on(0);
    SCY_REG = 0;
    chop_hits(1);
    sfx_scream();
    HIDE_SPRITES;
    fill_win_rect(0, 15, 20, 2, 0);
    {
        const char *t = "ER HACKT DIR\nDIE HAND AB.";
        uint8_t x = 4, y = 15;
        for (; *t; t++) { if (*t == '\n') { y++; x = 4; } else set_win_tile_xy(x++, y, tile_of(*t)); }
    }
    move_win(7, 0);
    wait_frames(70);
    fill_win_rect(0, 15, 20, 2, 0);
    move_win(7, 128); SHOW_SPRITES;
    set_win_tile_xy(0, 0, T_REMAINS);
    bstun = 180; bstate = WANDER; pick_wander(); mb_warp += 3;
    drone_on(65 + cur_level * 6);
    msg("LAUF! DU BLUTEST.");
}
static void jumpscare(void) {
    HIDE_SPRITES;
    scare_alt ^= 1;
    if (scare_alt) { BGP_REG = 0xFF; set_bkg_data(FACE_FIRST, 100, head_tiles); }   /* your own head */
    move_win(7, 0); sfx_alert(); BGP_REG = 0x1B;
    wait_frames(2); BGP_REG = 0xE4; wait_frames(scare_alt ? 12 : 7);
    move_win(7, 128);
    if (scare_alt) { BGP_REG = 0xFF; set_bkg_data(FACE_FIRST, 100, bg_tiles + FACE_FIRST * 16); BGP_REG = 0xE4; }
    SHOW_SPRITES;
}

static void finish_search(void) {
    uint8_t r;
    searching = 0;
    set_cell(search_i, T_CORPSE_OPEN);
    sfx_squelch();
    if (haskey[search_i]) {
        haskey[search_i] = 0; keys++; hud_keys(); sfx_key();
        if (keys >= keys_need) { set_cell(door_i, T_DOOR_OPEN); sfx_door(); msg("DIE TUER IST OFFEN!"); }
        else msg("IM MAGEN:SCHLUESSEL");
    } else {
        r = rand() % 6;
        if (r == 4) jumpscare();     /* it moves */
        if (r == 5) { sfx_scream(); if (md <= 12) bstate = HUNT; drone_on(65 + cur_level * 6); }   /* and it screams for him */
        msg(empty_msgs[r]);
    }
}

static void interact(void) {
    uint16_t i = (uint16_t)(py >> 3) * W + (px >> 3);
    uint8_t t;
    i = pdir == 0 ? i + W : pdir == 1 ? i - W : pdir == 2 ? i - 1 : i + 1;
    t = map[i];
    if (t == T_LOCKER) {
        hidden = 1; hide_seen = (bstate == HUNT && md <= 3);
        msg("LEISE ATMEN..."); sfx_door();
    } else if (t == T_CORPSE) {
        searching = 1; search_t = 0; search_i = i; msg("DU WUEHLST IN IHM...");
    } else if (t == T_DOOR) msg("VERSCHLOSSEN.");
    else if (t == T_CORPSE_OPEN) msg("DA IST NICHTS MEHR.");
    else if (t == T_HOOK) msg("ES TROPFT NOCH.");
}

/* one game frame; returns 0 = continue, 1 = level cleared, 2 = killed */
uint8_t level_frame(void) {
    uint8_t pcx, pcy, cx, cy, sp, show;
    read_joy();
    ltime++;
    /* --- player --- */
    running = 0;
    if (hidden) {
        if (joyp & (J_A | J_B)) { hidden = 0; msg(""); sfx_door(); }
    } else if (searching) {
        if (!(joy & J_A)) { searching = 0; msg("DU LAESST AB."); }
        else {
            search_t++;
            if ((search_t & 7) == 0) sfx_squelch();
            if (search_t == 12) msg("DU GREIFST HINEIN...");
            if (search_t == 28) msg("WARM. WEICH. NASS.");
            if (search_t == 44) msg("ETWAS GLEITET WEG...");
            if (search_t >= SEARCH_T) finish_search();
        }
    } else {
        if (!pmoving) {
            int8_t dx = 0, dy = 0;
            if (joyp & J_A) interact();
            else {
                if (joy & J_LEFT) { dx = -1; pdir = 2; }
                else if (joy & J_RIGHT) { dx = 1; pdir = 3; }
                else if (joy & J_UP) { dy = -1; pdir = 1; }
                else if (joy & J_DOWN) { dy = 1; pdir = 0; }
                if (dx || dy) {
                    uint8_t nx = (px >> 3) + dx, ny = (py >> 3) + dy;
                    if (walk[(uint16_t)ny * W + nx]) { ptx = nx << 3; pty = ny << 3; pmoving = 1; }
                }
            }
        }
        if (pmoving) {
            sp = 1;
            if ((joy & J_B) && stamina) { sp = 2; running = 1; stamina--; }
            while (sp--) {
                if (px < ptx) px++; else if (px > ptx) px--;
                if (py < pty) py++; else if (py > pty) py--;
            }
            if (px == ptx && py == pty) {
                pmoving = 0;
                update_light();
                {
                    uint16_t ci = (uint16_t)(py >> 3) * W + (px >> 3);
                    uint8_t mt = map[ci];
                    if (mt == T_DOOR_OPEN) return 1;
                    if (mt == T_REMAINS) { msg("DAS WARST DU."); sfx_squelch(); }
                    else if (wounded && (mt == T_FLOOR || mt == T_FLOOR2)) set_cell(ci, (px ^ py) & 8 ? T_BLOOD1 : T_BLOOD2);
                }
            }
        }
    }
    if (!running && stamina < STAM_MAX && (frame & 1)) stamina++;
    hud_stamina();
    /* --- butcher brain --- */
    pcx = px >> 3; pcy = py >> 3; cx = bx >> 3; cy = by >> 3;
    md = ad(pcx, cx) + ad(pcy, cy);
    if (alert_cd) alert_cd--;
    if (bstate == WANDER) {
        if (!hidden && (md <= (wounded ? 6 : 4) || (running && md <= 9) || (searching && md <= 7))) {
            bstate = HUNT; drone_on(65 + cur_level * 6); musicbox(0);
            if (!alert_cd) {
                sfx_alert(); alert_cd = 240;
                if (md <= 5 && !bstun) { bstun = 45; msg("ER STARRT DICH AN."); } else msg("ER KOMMT.");
            }
        }
    } else if (md >= 10 || (hidden && !hide_seen)) { bstate = WANDER; pick_wander(); drone_on(10 + cur_level * 6); musicbox(2); }
    bfs_run(BFS_BUDGET);
    bacc += bstate == HUNT ? hunt_spd : 80;
    if (bstun) { bstun--; bacc = 0; if (bstun == 100) msg("ER FRISST DEINE HAND"); }
    while (bacc >= 256) { bacc -= 256; butcher_step(); }
    if (!bstun && (!hidden || hide_seen) && ad(bx, px) < 5 && ad(by, py) < 5) {
        if (wounded || hidden) { killed_seen = hidden; return 2; }
        wound();
    }
    /* --- atmosphere --- */
    if (!--heart_t) {
        heart_t = md <= 4 ? 18 : md <= 8 ? 28 : md <= 13 ? 42 : 64;
        sfx_heart(md <= 8); set_win_tile_xy(0, 0, T_HEART); heart_big = 6;
        if (md <= 6 || wounded) BGP_REG = 0xF9;          /* vision pulses dark with every beat */
    }
    if (heart_big == 3) BGP_REG = 0xE4;
    SCX_REG = (md <= 2 && (frame & 2)) ? 1 : 0;   /* the floor shakes under his steps */
    if (!--taunt_t) {                     /* he talks to you */
        taunt_t = 160 + (rand() & 127);
        if (bstate == HUNT) msg(taunts[rand() & 7]);
        else if (md <= 8) msg(rand() & 1 ? "ICH HOERE DICH ATMEN" : "WO BIST DU, FERKEL?");
        else if (wounded && (rand() & 1)) msg(wmono[rand() & 3]);
        else if ((rand() & 3) == 0) msg(hallu[rand() & 3]);
    }
    /* hiding: he is right outside */
    if (hidden && md <= 3 && (ltime & 63) == 0) { msg((ltime & 64) ? "ER SCHNUEFFELT." : "ER STEHT VOR DIR."); sfx_whisper(); }
    /* the walls start to bleed */
    if ((ltime & 255) == 150) {
        uint16_t c = (uint16_t)(pcy + (rand() % 7) - 3) * W + pcx + (rand() % 7) - 3;
        if (c < N && map[c] == T_WALL) set_cell(c, T_WALLH);
    }
    /* footsteps that are not his */
    if (md > 12 && (ltime & 511) == 300 && (rand() & 1)) sfx_step(5);
    if (heart_big && !--heart_big) set_win_tile_xy(0, 0, T_HEART2);
    if (flick_on) { if (!--flick_on) SCY_REG = 0; }
    else if (!--flick_t) {
        flick_t = 350 + ((uint16_t)rand() << 2);
        flick_on = 3 + (rand() & 3); SCY_REG = 128; sfx_crackle();
        fake = (rand() % 3) == 0;         /* ...and sometimes he stands right behind you */
    }
    if (cur_level >= 2) {
        if (batt_on) { if (!--batt_on) { R2 = R2base; update_light(); sfx_click(); } }
        else if (!--batt_t) {
            batt_t = (cur_level == 2 ? 500 : 220) + ((uint16_t)rand() << 1);
            batt_on = 20 + (rand() & 31); R2 = 0; update_light(); sfx_click();
        }
    }
    if (!--scare_t) {
        scare_t = 1500 + ((uint16_t)rand() << 3);
        jumpscare();
    }
    if (rand() == 0 && (frame & 3) == 0) sfx_whisper();
    /* somebody else is being butchered somewhere in the dark */
    if (ltime == murder_at) { murder_t = 160; sfx_scream(); msg("JEMAND SCHREIT..."); }
    if (murder_t) {
        murder_t--;
        if (murder_t == 60 || murder_t == 45 || murder_t == 30) sfx_chop();
        if (murder_t == 10) {
            uint8_t k;
            uint16_t c;
            msg("...DANN STILLE.");
            for (k = 0; k < 40; k++) {      /* a fresh body appears somewhere unlit */
                c = (uint16_t)(1 + rand() % 14) * W + 1 + rand() % 18;
                if (!vis[c] && (map[c] == T_FLOOR || map[c] == T_FLOOR2)) { set_cell(c, T_REMAINS); set_cell(c + 1 < N && walk[c + 1] ? c + 1 : c, T_BLOOD1); break; }
            }
        }
    }
    /* the ones on the hooks are not all dead */
    if ((ltime & 255) == 77 && (rand() & 1)) {
        uint8_t k, cx2 = px >> 3, cy2 = py >> 3;
        for (k = 0; k < 4; k++) {
            uint16_t c = (uint16_t)cy2 * W + cx2;
            c = k == 0 ? c - 1 : k == 1 ? c + 1 : k == 2 ? c - W : c + W;
            if (map[c] == T_HOOK) { msg(moans[rand() & 3]); sfx_whisper(); break; }
        }
    }
    if (msg_t && !--msg_t) msg(""), msg_t = 0;
    /* --- draw --- */
    draw_player();
    show = flick_on || (uint8_t)(sq[ad(cx, pcx) > 9 ? 9 : ad(cx, pcx)] + sq[ad(cy, pcy) > 9 ? 9 : ad(cy, pcy)]) <= R2 + 1;
    if (flick_on && fake) {
        uint8_t sx = bx, sy = by;
        bx = pdir == 3 ? px - 8 : pdir == 2 ? px + 8 : px; by = pdir == 0 ? py - 8 : pdir == 1 ? py + 8 : py;
        draw_butcher(1, S_B_WALK1); bx = sx; by = sy;
        if (flick_on == 1) { fake = 0; sfx_alert(); }
    } else {
        draw_butcher(show, (banim & 8) ? S_B_WALK2 : S_B_WALK1);
        if (!show && md <= 9 && (ltime & 127) > 5) {   /* eyes in the dark */
            set_sprite_tile(1, S_EYES); set_sprite_prop(1, S_PALETTE); move_sprite(1, bx + 8, by + 8);
        }
    }
    return 0;
}

/* ------------------------------------------------------------ death */
static const char *const death_msgs[] = {
    "ER HAT DICH\nZERLEGT.", "DEIN KOPF HAENGT\nJETZT AM HAKEN.", "MORGEN GIBT ES\nWURST.",
    "DU HAST NOCH LANGE\nGESCHRIEN.", "ER HAT SICH\nZEIT GELASSEN.", "DEINE FINGER\nLIEGEN IM ABFLUSS.",
    "ER HAT DICH\nAUSGENOMMEN.", "DEINE ZAEHNE\nKLIMPERN IN\nSEINER TASCHE.", "DU WARST\nNOCH WACH,\nALS ER ANFING.",
    "ER HAT DEIN\nGESICHT BEHALTEN."};

static void blood_drip(void) {
    uint8_t r;
    fill_bkg_rect(0, 0, 20, 18, T_WHITE);
    wait_frames(4);
    for (r = 0; r < 18; r++) {
        if (r) fill_bkg_rect(0, r - 1, 20, 1, 0);
        fill_bkg_rect(0, r, 20, 1, T_DRIP);
        wait_frames(3);
    }
    fill_bkg_rect(0, 17, 20, 1, 0);
}
static void face_flash(uint8_t n) {
    uint8_t f;
    for (f = 0; f < n; f++) {
        BGP_REG = (rand() & 3) == 0 ? 0x1B : (rand() & 1) ? 0xE4 : 0xF9;
        SCX_REG = (f & 2) ? 2 : 254;
        if ((f & 7) == 0) sfx_squelch();
        wait_vbl_done();
    }
    BGP_REG = 0xE4; SCX_REG = 0;
}

static void death(void) {
    int16_t cxs[8], cys[8];
    int8_t vx[8], vy[8];
    uint8_t i, f;
    char num[3];
    drone_on(0); musicbox(0);
    draw_butcher(1, S_B_CHOP);
    SCY_REG = 0;
    wait_frames(10);
    chop_hits(3);
    if (nremains[cur_level] < 6) remains[cur_level][nremains[cur_level]++] = (uint16_t)(py >> 3) * W + (px >> 3);
    move_sprite(0, 0, 0);
    sfx_scream();
    for (i = 0; i < 8; i++) {
        cxs[i] = (int16_t)(px + 8) << 4; cys[i] = (int16_t)(py + 12) << 4;
        vx[i] = (int8_t)((rand() & 31) - 16); vy[i] = -(int8_t)(12 + (rand() & 31));
        set_sprite_tile(3 + i, S_CHUNK); set_sprite_prop(3 + i, 0);
    }
    for (f = 0; f < 56; f++) {
        for (i = 0; i < 8; i++) {
            cxs[i] += vx[i]; cys[i] += vy[i]; vy[i] += 2;
            move_sprite(3 + i, (uint8_t)(cxs[i] >> 4), (uint8_t)(cys[i] >> 4) + 8);
        }
        wait_vbl_done();
    }
    hide_all_sprites();
    HIDE_WIN;
    blood_drip();
    draw_face(5, 3, 0);
    face_flash(50);
    /* what is left of you */
    BGP_REG = 0xFF;
    cls();
    set_bkg_data(FACE_FIRST, 100, head_tiles);
    draw_face(5, 0, 0);
    wait_frames(2);
    BGP_REG = 0xE4;
    sfx_squelch();
    wait_frames(20);
    deaths++;
    if (killed_seen) type(1, 11, "ER HAT DICH\nGESEHEN.\nER OEFFNET\nDEN SPIND.");
    else type(1, 11, death_msgs[rand() % 10]);
    f = 37 + deaths;
    num[0] = '0' + f / 10; num[1] = '0' + f % 10; num[2] = 0;
    print(1, 16, "LEICHE NR.");
    print(12, 16, num);
    print(15, 17, "A:>");
    wait_button();
    snd_silence();
    fade_out();
    set_bkg_data(FACE_FIRST, 100, bg_tiles + FACE_FIRST * 16);
}

/* ------------------------------------------------------------ screens */
static const char *const lvl_name[NLEVELS] = {
    "DER KELLER", "DER KUEHLRAUM", "DIE WURSTKUECHE", "DER SCHLACHTRAUM", "SEIN ZIMMER"};
static const char *const lvl_text[NLEVELS] = {
    "DU WACHST AUF.\nES RIECHT NACH\nEISEN UND FAEULNIS.\n\nIRGENDWO SCHAERFT\nJEMAND EIN MESSER.",
    "SIE HAENGEN HIER\nWIE SCHWEINE.\n\nEINER VON IHNEN\nATMET NOCH.",
    "DER FLEISCHWOLF\nLAEUFT NOCH.\n\nRENN NICHT.\nER HOERT ALLES.",
    "DEINE LAMPE\nSTIRBT.\n\nER NICHT.",
    "HIER SCHLAEFT ER.\nHIER ISST ER.\n\nUND HEUTE\nBIST DU SEIN GAST."};

static const char *const lvl_caption[NLEVELS] = {
    "DU HAST DURCHS\nSCHLUESSELLOCH\nGESEHEN.",
    "ES SIND SO VIELE.",
    "DER LETZTE, DER\nHIER WEGLAUFEN\nWOLLTE.",
    "ER WARTET SCHON.",
    "ES GIBT ESSEN.\nES GIBT DICH."};
static void picture(const uint8_t *tiles) {
    BGP_REG = 0xFF;
    cls();
    set_bkg_data(FACE_FIRST, 100, tiles ? tiles : bg_tiles + FACE_FIRST * 16);
    draw_face(5, 0, 0);
    wait_frames(20); BGP_REG = 0xFE; wait_frames(20); BGP_REG = 0xF9; wait_frames(20); BGP_REG = 0xE4;
}
static void restore_face(void) { set_bkg_data(FACE_FIRST, 100, bg_tiles + FACE_FIRST * 16); }

static void intro(void) {
    {
        static const uint8_t *const pics[NLEVELS] = {scene_keyhole, scene_hooks, head_tiles, 0, scene_dinner};
        HIDE_WIN; hide_all_sprites();
        SCY_REG = 0; SCX_REG = 0;
        snd_silence();
        mb_warp = 2 + cur_level * 2; musicbox(2);
        picture(pics[cur_level]);
        type(1, 12, lvl_caption[cur_level]);
        if (cur_level == 3) { wait_frames(60); face_flash(20); }
        wait_or_button(200);
        fade_out();
        restore_face();
    }
    char nr[2];
    HIDE_WIN; hide_all_sprites();
    SCY_REG = 0; SCX_REG = 0;
    cls(); BGP_REG = 0xE4;
    drone_on(4);
    nr[0] = '1' + cur_level; nr[1] = 0;
    print(1, 1, "TEIL"); print(6, 1, nr);
    print(1, 3, lvl_name[cur_level]);
    type(1, 6, lvl_text[cur_level]);
    if (cur_level == 0) print(1, 14, "A: DURCHSUCHEN,\n   VERSTECKEN\nB: RENNEN");
    wait_or_button(240);
    fade_out();
}

static void title(void) {
    uint16_t t = 0;
    HIDE_WIN; hide_all_sprites();
    snd_silence();
    DISPLAY_OFF;
    SCY_REG = 0; SCX_REG = 0;
    cls();
    print(4, 1, "SCHLACHTHAUS");
    print(1, 17, "(C) 2026 FLO LENZ");
    draw_face(5, 4, 0);
    BGP_REG = 0xE4;
    DISPLAY_ON;
    musicbox(1);
    joy = joypad();
    while (1) {
        wait_vbl_done(); read_joy(); t++;
        print(4, 16, (t & 32) ? "DRUECK START" : "            ");
        if ((t & 255) == 200) BGP_REG = 0xFF;
        if ((t & 255) == 203) BGP_REG = 0xE4;
        if ((t & 511) == 400) { BGP_REG = 0x1B; sfx_crackle(); }
        if ((t & 511) == 402) BGP_REG = 0xE4;
        if (joyp & J_START) break;
    }
    initrand(DIV_REG | (t << 8));
    musicbox(0);
    sfx_chop();
    fade_out();
}

static void ending(void) {
    uint8_t f;
    HIDE_WIN; hide_all_sprites();
    cls(); BGP_REG = 0xE4;
    snd_silence();
    type(1, 2, "DU BIST DRAUSSEN.\n\nREGEN.\nKALTE LUFT.\nDU LEBST.");
    wait_or_button(90);
    type(1, 10, "EIN AUTO HAELT.\nDER FAHRER\nSTEIGT AUS.");
    wait_or_button(90);
    cls();
    mb_warp = 8; musicbox(3);
    type(1, 6, "ER LAECHELT.\n\nER TRAEGT EINE\nSCHWEINEMASKE.");
    wait_frames(120);
    musicbox(0);
    cls();
    draw_face(5, 4, 0);
    sfx_chop();
    face_flash(30);
    sfx_scream();
    for (f = 0; f < 60; f++) { SCX_REG = (f & 2) ? 3 : 253; wait_vbl_done(); }
    SCX_REG = 0;
    blood_drip();
    wait_frames(60);
    drone_on(2);
    type(2, 5, "ES WAR NIE\nNUR EINER.");
    wait_frames(90);
    print(2, 10, "ENDE");
    wait_button();
    snd_silence();
    fade_out();
}

void main(void) {
    uint8_t r;
    DISPLAY_OFF;
    SPRITES_8x16;
    set_bkg_data(0, BG_COUNT, bg_tiles);
    set_sprite_data(SPR_BASE, SPR_COUNT, spr_tiles);
    snd_init();
    CRITICAL { add_VBL(snd_update); }
    set_interrupts(VBL_IFLAG);
    SHOW_BKG;
    DISPLAY_ON;
    while (1) {
        title();
        cur_level = 0;
        while (cur_level < NLEVELS) {
            intro();
            load_level();
            frame = 0;
            while (1) {
                wait_vbl_done();
                frame++;
                r = level_frame();
                if (r) break;
            }
            if (r == 1) { drone_on(0); sfx_door(); fade_out(); cur_level++; }
            else death();
        }
        ending();
    }
}
