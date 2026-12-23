/* Optional reference for the P4 application. This header does not configure GPIOs.
 * Call every 1 ms with the actual elapsed sampling interval enforced by the caller.
 * Only for Dock operation. The Core service port needs its own USB current policy.
 * Initialize to zero after boot and each source change. Disable GPIO13 first.
 * GPIO17 is filtered, so this guard cannot catch microsecond brownouts.
 * Light line at J4: 5 V from GPIO13, data from GPIO33. Drop the light request when
 * GPIO14 goes low (short at J4 or at rear contact b9) or after an unexplained reset
 * with the light on, and do not repeat it without the user.
 */
#ifndef MARATUS_REVD_DOCK_H
#define MARATUS_REVD_DOCK_H

#include <stdbool.h>
#include <stdint.h>

enum { REVD_BL_NORMAL = 100, REVD_BL_BEEP = 40,
       REVD_BL_LOW = 80, REVD_BL_LOW_BEEP = 20, REVD_SETTLE_MS = 10,
       REVD_BL_LIGHT = 50, REVD_BL_LIGHT_BEEP = 10,
       REVD_LIGHT_MA = 100, REVD_LIGHT_BEEP_MA = 80,
       REVD_AUDIO_DB = -6 };   /* digital level of full scale on a Dock, and anywhere while V_ACC
                                is on (U6's lowest limit); `beep` stands for any sound */

typedef struct {
    uint8_t healthy_ms;
    uint8_t dim_ms;
    uint8_t strong_ms;
    uint8_t light_ms;
    bool strong;
    uint8_t backlight_pct;  /* set GPIO2 PWM to this percentage */
    bool audio;             /* permission for GPIO6, the amplifier's enable; samples at most REVD_AUDIO_DB */
    bool light;             /* GPIO13. V_ACC for J4, also on rear contact b9 */
    uint8_t light_ma;       /* scale all LEDs of the light line to this sum, idle current included */
    bool ready;
} revd_dock_t;

static inline void revd_dock_tick(revd_dock_t *d, bool qualified_dock,
                                  uint16_t vsys_mv, uint8_t request_pct, bool beep,
                                  bool light)
{
    /* Input is the calibrated rail estimate after compensating the 3:1 divider.
       Supply guard thresholds are prototype choices to verify on the bench. */
    if (!qualified_dock || vsys_mv < 4200 || vsys_mv > 5500) {
        *d = (revd_dock_t){0};
        return;
    }
    if (!d->ready) {
        if (vsys_mv < 4400) d->healthy_ms = 0;
        else if (d->healthy_ms < 50) ++d->healthy_ms;
        d->ready = d->healthy_ms >= 50;
        if (!d->ready) return;
    }
    /* Dim first. The TPS61169 reference filter has a typical 1 ms time constant.
       Stop the sound before the next slow ramp towards normal brightness. */
    /* Require 100 consecutive healthy samples under load before brightening.
       A weak supply returns to the conservative profile immediately. */
    if (vsys_mv < 4550) d->strong = false;
    if (vsys_mv < 4650) d->strong_ms = 0;
    else if (d->strong_ms < 100) ++d->strong_ms;
    if (d->strong_ms >= 100) d->strong = true;
    uint8_t cap = d->strong ? (beep ? REVD_BL_BEEP : REVD_BL_NORMAL)
                            : (beep ? REVD_BL_LOW_BEEP : REVD_BL_LOW);
    /* The Core cannot read the Dock's source class: the light has to fit a 1.5 A source. */
    if (light) cap = beep ? REVD_BL_LIGHT_BEEP : REVD_BL_LIGHT;
    uint8_t target = request_pct > cap ? cap : request_pct;
    if (d->backlight_pct > target) d->backlight_pct = target;
    else if (d->backlight_pct < target) ++d->backlight_pct;
    d->audio = beep && d->dim_ms >= REVD_SETTLE_MS;
    if (!beep) d->dim_ms = 0;
    else if (d->dim_ms < REVD_SETTLE_MS) ++d->dim_ms;
    /* The light starts 10 ms after the backlight is down and never during a beep. */
    if (!light) {
        d->light = false;
        d->light_ms = 0;
    } else if (!d->light && !beep && ++d->light_ms > REVD_SETTLE_MS) {
        d->light = true;
    }
    d->light_ma = !d->light ? 0 : beep ? REVD_LIGHT_BEEP_MA : REVD_LIGHT_MA;
}
#endif
