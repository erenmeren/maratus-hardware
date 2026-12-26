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
        assert(d.backlight_pct == 100 && d.audio && d.light && d.light_ma == 1000);
    }
    revd_dock_tick(&d, true, 3899, 100, true, true);
    assert(!d.ready && !d.audio && !d.light && !d.backlight_pct);
    for (int n = 0; n < 100; ++n) revd_dock_tick(&d, true, 4900, 5, true, false);
    assert(d.ready && d.audio && d.backlight_pct == 5);
    revd_dock_tick(&d, true, 5501, 100, true, false);
    assert(!d.ready && !d.audio && !d.backlight_pct);
    /* REDUCE dims nothing. HOT: light off, screen at 40 %. Both come back by themselves. HOLD switches everything off. */
    revd_thermal_t t = REVD_THERMAL_INIT;
    for (int i = 0; i < 200; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
    assert(d.audio && d.light && d.backlight_pct == 100);
    for (int i = 0; i < 19; ++i)
        assert(revd_thermal_sample(&t, true, 790, true, 799, 690) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 790, true, 799, 690) == REVD_RUN);
    assert(revd_thermal_sample(&t, true, 850, true, 400, 690) == REVD_REDUCE);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
    assert(d.audio && d.light && d.light_ma == 1000 && d.backlight_pct == 100);
    /* HOT by the chip, by the Dock and by a broken sensor in the Dock. */
    const int16_t hot[][2] = {{900, 500}, {600, 700}, {600, REVD_DOCK_UNKNOWN}, {900, REVD_NO_DOCK}};
    for (int k = 0; k < 4; ++k) {
        bool docked = hot[k][1] != REVD_NO_DOCK;
        t = (revd_thermal_t){REVD_RUN, 0};
        assert(revd_thermal_sample(&t, true, hot[k][0], true, 400, hot[k][1]) == REVD_HOT);
        revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
        assert(d.ready && d.audio && !d.light && !d.light_ma && d.backlight_pct == 40);
        assert(revd_thermal_pct(&t, 100) == 40 && revd_thermal_pct(&t, 15) == 15);
        for (int i = 0; i < 1000; ++i)      /* not cool enough yet */
            assert(revd_thermal_sample(&t, true, docked ? 700 : 800, true, 400, docked ? 400 : REVD_NO_DOCK) == REVD_HOT);
        for (int i = 0; i < 1000 && docked; ++i)
            assert(revd_thermal_sample(&t, true, 600, true, 400, 440) == REVD_HOT);
        for (int i = 0; i < 299; ++i)
            assert(revd_thermal_sample(&t, true, 699, true, 400, docked ? 439 : REVD_NO_DOCK) == REVD_HOT);
        for (int i = 0; i < 21; ++i) revd_thermal_sample(&t, true, 699, true, 400, docked ? 439 : REVD_NO_DOCK);
        assert(t.mode == REVD_RUN);
        for (int i = 0; i < 100; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, true);
        assert(d.light && d.light_ma == 1000 && d.backlight_pct == 100);
    }
    assert(revd_thermal_sample(&t, false, 0, true, 950, 500) == REVD_HOLD);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true, false);
    assert(!d.ready && !d.backlight_pct && !d.audio && !revd_thermal_pct(&t, 100));
    for (int i = 0; i < 599; ++i) revd_thermal_sample(&t, true, 650, true, 650, 400);
    assert(revd_thermal_sample(&t, true, 650, false, 0, 400) == REVD_HOLD);
    for (int i = 0; i < 600; ++i) revd_thermal_sample(&t, true, 650, true, 650, 400);
    assert(t.mode == REVD_HOT);
    for (int i = 0; i < 320; ++i) revd_thermal_sample(&t, true, 650, true, 650, 400);
    assert(t.mode == REVD_RUN);
    assert(revd_thermal_sample(&t, false, 0, true, 400, 400) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 970, false, 0, REVD_NO_DOCK) == REVD_HOLD);
    puts("PASS thermal policy. Both chips and the Dock, missing samples, light off and screen at 40 % when hot, both back by themselves, hold and staged recovery.");
    puts("PASS host logic only. Qualification, start delay, ramp, no mutual dimming, dropout and recovery.");
}
