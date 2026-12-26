/* Optional reference for the P4 application, Core E5 on the Dock E10. This header does not configure GPIOs.
 * Call every 1 ms with the actual elapsed sampling interval enforced by the caller.
 * The Dock switches on only with a USB PD source that gives 9 V and 2 A, and the light line has a converter of its own,
 * so the brightness, the sound and the light line do not limit each other (reports: Dock budget, tools/revd_paths.py). What remains is a guard
 * against a wrong or failing supply. Heat has its own policy in revd_thermal.h.
 * Only for Dock operation. The Core service port needs its own USB current policy.
 * Initialize to zero after boot and each source change. Disable GPIO13 first.
 * GPIO17 is filtered, so this guard cannot catch microsecond brownouts.
 * Light line in the Dock: GPIO13 switches it on over rear contact b12, data from GPIO22 over b11. On the Dock GPIO12 (b8, pull-up in the Core) is the
 * strip's fault line: the Dock's switch U2 holds it low while it limits, 3 to 11 ms after it began. GPIO14 goes low on a short at contact b12
 * itself. revd_light_tick() turns the light off for both, and after repeated losses of power.
 */
#ifndef MARATUS_REVD_DOCK_H
#define MARATUS_REVD_DOCK_H

#include <stdbool.h>
#include <stdint.h>

/* Prototype choices, to verify on the bench. 1000 mA: all LEDs together, on average, idle current
 * included. One colour and the rainbow at full level stay below it. White is set to the level that draws 1000 mA, once and for
 * all looks: it does not depend on the screen or the sound. The Dock's switch U2 limits at 1.02 A at the earliest. */
enum { REVD_START_MV = 4300, REVD_STOP_MV = 3900, REVD_MAX_MV = 5500, REVD_SETTLE_MS = 50, REVD_LIGHT_MA = 1000 };

typedef struct {
    uint8_t healthy_ms;
    uint8_t backlight_pct;  /* set GPIO2 PWM to this percentage */
    bool audio;             /* permission for GPIO6, the amplifier's enable; full digital level */
    bool light;             /* GPIO13. V_ACC on rear contact b12, which switches the Dock's light line */
    uint16_t light_ma;      /* scale all LEDs of the light line to this sum */
    bool ready;
} revd_dock_t;

static inline void revd_dock_tick(revd_dock_t *d, bool qualified_dock,
                                  uint16_t vsys_mv, uint8_t request_pct, bool sound,
                                  bool light)
{
    /* Input is the calibrated rail estimate after compensating the 3:1 divider. */
    if (!qualified_dock || vsys_mv < REVD_STOP_MV || vsys_mv > REVD_MAX_MV) {
        *d = (revd_dock_t){0};
        return;
    }
    if (!d->ready) {
        if (vsys_mv < REVD_START_MV) d->healthy_ms = 0;
        else if (d->healthy_ms < REVD_SETTLE_MS) ++d->healthy_ms;
        d->ready = d->healthy_ms >= REVD_SETTLE_MS;
        if (!d->ready) return;
    }
    uint8_t target = request_pct > 100 ? 100 : request_pct;
    if (d->backlight_pct > target) d->backlight_pct = target;
    else if (d->backlight_pct < target) ++d->backlight_pct;
    d->audio = sound;
    d->light = light;
    d->light_ma = light ? REVD_LIGHT_MA : 0;
}

/* The light line stays off after a fault until the user switches it on again. Screen and sound go on as usual.
 * 1. A short circuit: GPIO12 or GPIO14 is low for 20 ms with the light on.
 * 2. The charger gives up: the power goes twice in a row within a minute after the light came on. The Core then starts a third time without the
 *    light instead of starting over and over. `starts` has to survive the loss of power: write it to the flash when it changes, before GPIO13. */
enum { REVD_FAULT_MS = 20, REVD_LIGHT_STARTS = 2, REVD_LIGHT_GOOD_MS = 60000 };
typedef struct {
    uint8_t starts;         /* from the flash at start-up */
    bool fault, on;
    uint8_t low_ms;
    uint16_t on_ms;
} revd_light_t;

/* Call every ms. Returns whether the light may be on. */
static inline bool revd_light_tick(revd_light_t *l, bool request, bool faults_high)
{
    if (!request || l->fault || (!l->on && l->starts >= REVD_LIGHT_STARTS)) {
        if (!request && l->on) l->starts = 0;       /* switched off on purpose: no fault */
        l->on = false;
        return false;
    }
    if (!l->on) {
        l->on = true;
        l->low_ms = 0;
        l->on_ms = 0;
        ++l->starts;
    }
    l->low_ms = faults_high ? 0 : l->low_ms + 1;
    if (l->low_ms >= REVD_FAULT_MS) l->fault = true;
    if (l->on_ms < REVD_LIGHT_GOOD_MS && ++l->on_ms == REVD_LIGHT_GOOD_MS) l->starts = 0;
    if (l->fault) l->on = false;
    return l->on;
}

/* The user switches the light on. */
static inline void revd_light_user_on(revd_light_t *l) { *l = (revd_light_t){0}; }
#endif
