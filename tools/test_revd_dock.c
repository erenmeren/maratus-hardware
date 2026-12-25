#include <assert.h>
#include <stdio.h>
#include "../hardware/firmware-reference/revd_thermal.h"

int main(void) {
    revd_dock_t d = {0};
    for (int n = 0; n < 100; ++n) {
        revd_dock_tick(&d, false, 5000, 100, true, true);
        assert(!d.ready && !d.backlight_pct && !d.audio && !d.light && !d.light_ma);
    }
    for (int n = 0; n < 49; ++n) {
        revd_dock_tick(&d, true, 4300, 255, true, true);
        assert(!d.ready && !d.backlight_pct && !d.audio && !d.light);
    }
    revd_dock_tick(&d, true, 4299, 100, false, false);
    assert(!d.healthy_ms);
    for (int n = 0; n < 200; ++n) revd_dock_tick(&d, true, 4300, 255, false, false);
    assert(d.ready && d.backlight_pct == 100);
    /* Nothing dims anything else: full light, sound and light line together, also at the lowest calculated rail. */
    for (int n = 0; n < 200; ++n) {
        revd_dock_tick(&d, true, n & 1 ? 4060 : 4900, 100, true, true);
        assert(d.backlight_pct == 100 && d.audio && d.light && d.light_ma == 100);
    }
    revd_dock_tick(&d, true, 3899, 100, true, true);
    assert(!d.ready && !d.audio && !d.light && !d.backlight_pct);
    for (int n = 0; n < 100; ++n) revd_dock_tick(&d, true, 4900, 5, true, false);
    assert(d.ready && d.audio && d.backlight_pct == 5);
    revd_dock_tick(&d, true, 5501, 100, true, false);
    assert(!d.ready && !d.audio && !d.backlight_pct);
    /* Heat: the only thing that still dims. */
    revd_thermal_t t = REVD_THERMAL_INIT;
    for (int i = 0; i < 200; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
    assert(!d.audio && !d.light && d.backlight_pct == 50);
    for (int i = 0; i < 19; ++i)
        assert(revd_thermal_sample(&t, true, 590, true, 599) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 590, true, 599) == REVD_RUN);
    for (int i = 0; i < 100; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
    assert(d.audio && d.light && d.backlight_pct == 100);
    assert(revd_thermal_sample(&t, true, 650, true, 400) == REVD_REDUCE);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
    assert(!d.audio && !d.light && d.backlight_pct == 50);
    assert(revd_thermal_sample(&t, false, 0, true, 750) == REVD_HOLD);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, false);
    assert(!d.ready && !d.backlight_pct && !d.audio);
    for (int i = 0; i < 19; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(revd_thermal_sample(&t, true, 550, false, 0) == REVD_HOLD);
    for (int i = 0; i < 20; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(t.mode == REVD_REDUCE);
    for (int i = 0; i < 20; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(t.mode == REVD_RUN);
    assert(revd_thermal_sample(&t, false, 0, true, 400) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 770, false, 0) == REVD_HOLD);
    puts("PASS thermal policy. Both sensors, missing sample, immediate caps, hold and staged recovery.");
    puts("PASS host logic only. Qualification, start delay, ramp, no mutual dimming, dropout and recovery.");
}
