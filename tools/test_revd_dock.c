#include <assert.h>
#include <stdio.h>
#include "../hardware/firmware-reference/revd_thermal.h"

int main(void) {
    revd_dock_t d = {0};
    for (int n = 0; n < 100; ++n) {
        revd_dock_tick(&d, false, 5000, 100, true);
        assert(!d.ready && !d.backlight_pct && !d.buzzer && !d.accessory);
    }
    for (int n = 0; n < 49; ++n) {
        revd_dock_tick(&d, true, 4400, 255, false);
        assert(!d.ready && !d.backlight_pct);
    }
    revd_dock_tick(&d, true, 4399, 100, false);
    assert(!d.healthy_ms);
    for (int n = 0; n < 150; ++n) {
        revd_dock_tick(&d, true, 4400, 100, false);
        assert(!d.accessory && !d.buzzer && d.backlight_pct <= 80);
    }
    assert(d.ready && !d.strong && d.backlight_pct == 80);
    for (int n = 0; n < 99; ++n) revd_dock_tick(&d, true, 4650, 100, false);
    assert(!d.strong && d.backlight_pct == 80);
    revd_dock_tick(&d, true, 4650, 100, false);
    assert(d.strong && d.backlight_pct == 81);
    for (int n = 0; n < 20; ++n) revd_dock_tick(&d, true, 4550, 100, false);
    assert(d.strong && d.backlight_pct == 100);
    for (int n = 0; n < 11; ++n) revd_dock_tick(&d, true, 4650, 100, true);
    assert(d.buzzer && d.backlight_pct == 40);
    revd_dock_tick(&d, true, 4549, 100, false);
    assert(!d.strong && !d.buzzer);
    for (int n = 0; n < 10; ++n) {
        revd_dock_tick(&d, true, 4200, 100, true);
        assert(!d.buzzer && d.backlight_pct == 20);
    }
    revd_dock_tick(&d, true, 4300, 100, true);
    assert(d.buzzer && d.backlight_pct == 20);
    revd_dock_tick(&d, true, 4300, 100, false);
    assert(!d.buzzer && d.backlight_pct == 21);
    revd_dock_tick(&d, true, 4300, 100, true);
    assert(!d.buzzer);
    revd_dock_tick(&d, true, 4199, 100, true);
    assert(!d.ready && !d.buzzer && !d.backlight_pct);
    for (int n = 0; n < 100; ++n) revd_dock_tick(&d, true, 4600, 5, true);
    assert(d.ready && d.buzzer && d.backlight_pct == 5);
    revd_dock_tick(&d, true, 5501, 100, true);
    assert(!d.ready && !d.buzzer && !d.backlight_pct);
    revd_thermal_t t = REVD_THERMAL_INIT;
    for (int i = 0; i < 200; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, true);
    assert(!d.buzzer && d.backlight_pct == 50);
    for (int i = 0; i < 19; ++i)
        assert(revd_thermal_sample(&t, true, 590, true, 599) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 590, true, 599) == REVD_RUN);
    for (int i = 0; i < 100; ++i) revd_dock_guarded_tick(&d, &t, true, 4900, 100, false);
    assert(d.backlight_pct == 100);
    assert(revd_thermal_sample(&t, true, 650, true, 400) == REVD_REDUCE);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true);
    assert(!d.buzzer && d.backlight_pct == 50);
    assert(revd_thermal_sample(&t, false, 0, true, 750) == REVD_HOLD);
    revd_dock_guarded_tick(&d, &t, true, 4900, 100, true);
    assert(!d.ready && !d.backlight_pct && !d.buzzer);
    for (int i = 0; i < 19; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(revd_thermal_sample(&t, true, 550, false, 0) == REVD_HOLD);
    for (int i = 0; i < 20; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(t.mode == REVD_REDUCE);
    for (int i = 0; i < 20; ++i) revd_thermal_sample(&t, true, 550, true, 550);
    assert(t.mode == REVD_RUN);
    assert(revd_thermal_sample(&t, false, 0, true, 400) == REVD_REDUCE);
    assert(revd_thermal_sample(&t, true, 770, false, 0) == REVD_HOLD);
    puts("PASS thermal policy. Both sensors, missing sample, immediate caps, hold and staged recovery.");
    puts("PASS host logic only. Qualification, start delay, ramp, voltage hysteresis, dim before beep, dropout and recovery.");
}
