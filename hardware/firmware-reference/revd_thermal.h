/* Prototype policy for the P4 application. This is not a temperature driver.
 * Sample once per second. Use calibrated temperatures in tenths of a degree C. Mark missing, stale and out-of-range samples
 * invalid. When the C5 is switched off on purpose, pass the P4's value for it. Keep this state across source changes. On cold
 * boot use REVD_THERMAL_INIT.
 * In a very hot room the light line goes off and the screen down to REVD_HOT_PCT. Both come back by themselves when it is cool
 * again (owner, 2026-12-26). Nothing else dims them. Meanwhile the screen says so in one line over its normal page, and the light line blinks
 * red at a tenth of its level, half a second on, half a second off: 70 mA on average, 1.5 to 2 K in the Dock by the heat model.
 * No light before the first sample on the Dock, also when the Core was used alone before or the Dock went for less than a second. REDUCE only asks for less CPU and radio background work. HOLD is a
 * protective stop against a fault or a covered device, not a working state.
 * The data sheets give 85 C of ambient for the P4 and the C5 module, no limit for the die (esp32-p4 5.2, C5-WROOM 6.2).
 * Thresholds are project choices from a heat model, to characterize on a populated board.
 *
 * The Dock's temperature: contact board TH101 at rear contact b9, GPIO20, ADC1 channel 4. GPIO20 stays an input on the Dock.
 * tools/dock_heat.py has the voltages. Without software the contact board's U3 switches the light off at 78 to 84 C
 * and when TH101 is open or shorted.
 * Put the task that samples and calls this under a watchdog that resets the P4: a reset switches the light off.
 */
#ifndef MARATUS_REVD_THERMAL_H
#define MARATUS_REVD_THERMAL_H

#include <stdbool.h>
#include <stdint.h>
#include "revd_dock.h"

typedef enum { REVD_RUN, REVD_REDUCE, REVD_HOT, REVD_HOLD } revd_heat_mode_t;
typedef struct {
    revd_heat_mode_t mode;
    uint16_t cool_seconds;
    bool sampled, warn;     /* sampled: on the Dock, its temperature is known; warn: it is cool enough for the red light */
} revd_thermal_t;

#define REVD_THERMAL_INIT {REVD_REDUCE, 0, false, false}
#define REVD_NO_DOCK INT16_MIN      /* the Core is not on the Dock */
#define REVD_DOCK_UNKNOWN INT16_MAX /* on the Dock, TH101 open or shorted: treated as too hot */
enum { REVD_HOT_PCT = 40, REVD_WARN_MA = 70, REVD_WARN_DC = 750 }; /* U3 cuts the light at 776 at the earliest */

/* REDUCE and HOT are requests to the caller to put off background work; start no firmware update in HOT or HOLD.
 * HOLD switches display, sound and light off. Keep the supervisory task alive to check recovery. */
static inline revd_heat_mode_t revd_thermal_sample(revd_thermal_t *state,
        bool p4_valid, int16_t p4_dc, bool c5_valid, int16_t c5_dc, int16_t dock_dc)
{
    bool docked = dock_dc != REVD_NO_DOCK;
    int16_t p4 = p4_valid ? p4_dc : INT16_MIN, c5 = c5_valid ? c5_dc : INT16_MIN;
    int16_t peak = p4 > c5 ? p4 : c5;
    state->sampled = docked;
    state->warn = docked && dock_dc < REVD_WARN_DC;
    if (peak >= 950) {
        state->mode = REVD_HOLD;
        state->cool_seconds = 0;
    } else if (peak >= 900 || (docked && dock_dc >= 700)) {
        if (state->mode < REVD_HOT) state->mode = REVD_HOT;
        state->cool_seconds = 0;
    } else if (!p4_valid || !c5_valid || peak >= 850) {
        if (state->mode == REVD_RUN) state->mode = REVD_REDUCE;
        state->cool_seconds = 0;
    } else if (state->mode != REVD_RUN) {
        /* Light and screen add up to 16 K to the P4 and 25 K to the Dock: come back only when that fits again. */
        bool hot = state->mode == REVD_HOT;
        bool cool = peak < (hot && docked ? 700 : 800) && (!hot || !docked || dock_dc < 440);
        uint16_t wait = state->mode == REVD_HOLD ? 600 : hot ? 300 : 20;
        if (!cool) {
            state->cool_seconds = 0;
        } else if (++state->cool_seconds >= wait) {
            state->mode = (revd_heat_mode_t)(state->mode - 1);
            state->cool_seconds = 0;
        }
    }
    return state->mode;
}

/* The screen's level in HOT, also for the Core without a Dock. */
static inline uint8_t revd_thermal_pct(const revd_thermal_t *t, uint8_t request_pct)
{
    return t->mode == REVD_HOLD ? 0 : t->mode == REVD_HOT && request_pct > REVD_HOT_PCT ? REVD_HOT_PCT : request_pct;
}

/* Call every ms. `light` comes from revd_light_tick(). With light_ma at REVD_WARN_MA the light line blinks red. */
static inline void revd_dock_guarded_tick(revd_dock_t *d, revd_thermal_t *t,
        bool qualified, uint16_t vsys_mv, uint8_t request_pct, bool beep, bool light)
{
    bool hot = t->mode == REVD_HOT;
    if (!qualified) t->sampled = t->warn = false;   /* the Dock went: its last temperature does not count any more */
    revd_dock_tick(d, qualified && t->mode != REVD_HOLD, vsys_mv, revd_thermal_pct(t, request_pct), beep,
                   light && t->sampled && (!hot || t->warn));
    if (hot && d->light) d->light_ma = REVD_WARN_MA;
}
#endif
