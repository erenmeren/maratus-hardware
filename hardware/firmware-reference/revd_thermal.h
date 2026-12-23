/* Prototype policy for the P4 application. This is not a temperature driver.
 * Sample once per second. Use calibrated silicon temperatures in tenths of
 * a degree C. Mark missing, stale and out-of-range samples invalid. Keep this
 * state across source changes. On cold boot use REVD_THERMAL_INIT.
 * Thresholds are project choices to characterize on a populated board.
 */
#ifndef MARATUS_REVD_THERMAL_H
#define MARATUS_REVD_THERMAL_H

#include <stdbool.h>
#include <stdint.h>
#include "revd_dock.h"

typedef enum { REVD_RUN, REVD_REDUCE, REVD_HOLD } revd_heat_mode_t;
typedef struct {
    revd_heat_mode_t mode;
    uint8_t cool_seconds;
} revd_thermal_t;

#define REVD_THERMAL_INIT {REVD_REDUCE, 0}

/* Both REDUCE and HOLD are requests to the caller to throttle CPU and radio.
 * HOLD also calls for suspending nonessential work and blanking the display.
 * Keep the supervisory task alive to check recovery. */
static inline revd_heat_mode_t revd_thermal_sample(revd_thermal_t *state,
        bool p4_valid, int16_t p4_dc, bool c5_valid, int16_t c5_dc)
{
    int16_t peak = p4_dc > c5_dc ? p4_dc : c5_dc;
    if ((p4_valid && p4_dc >= 750) || (c5_valid && c5_dc >= 750)) {
        state->mode = REVD_HOLD;
        state->cool_seconds = 0;
    } else if (!p4_valid || !c5_valid || peak >= 650) {
        if (state->mode == REVD_RUN) state->mode = REVD_REDUCE;
        state->cool_seconds = 0;
    } else if (state->mode != REVD_RUN && peak < 600) {
        if (++state->cool_seconds >= 20) {
            state->mode = state->mode == REVD_HOLD ? REVD_REDUCE : REVD_RUN;
            state->cool_seconds = 0;
        }
    } else {
        state->cool_seconds = 0;
    }
    return state->mode;
}

/* Call every ms. The power guard can always tighten the thermal cap. */
static inline void revd_dock_guarded_tick(revd_dock_t *d, const revd_thermal_t *t,
        bool qualified, uint16_t vsys_mv, uint8_t request_pct, bool beep, bool light)
{
    bool run = t->mode == REVD_RUN;
    uint8_t pct = run || request_pct < 50 ? request_pct : 50;
    revd_dock_tick(d, qualified && t->mode != REVD_HOLD, vsys_mv, pct, beep && run, light && run);
}
#endif
