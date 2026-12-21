#include <assert.h>
#include <stdio.h>
#include "../hardware/firmware-reference/revc_dock.h"

int main(void) {
    revc_dock_t d = {0};
    for (int n = 0; n < 100; ++n) {
        revc_dock_tick(&d, false, 5000, 100, true);
        assert(!d.ready && !d.backlight_pct && !d.buzzer && !d.accessory);
    }
    for (int n = 0; n < 49; ++n) {
        revc_dock_tick(&d, true, 4400, 255, false);
        assert(!d.ready && !d.backlight_pct);
    }
    revc_dock_tick(&d, true, 4399, 100, false);
    assert(!d.healthy_ms);
    for (int n = 0; n < 150; ++n) {
        revc_dock_tick(&d, true, 4400, 100, false);
        assert(!d.accessory && !d.buzzer && d.backlight_pct <= 75);
    }
    assert(d.ready && !d.strong && d.backlight_pct == 55);
    for (int n = 0; n < 99; ++n) revc_dock_tick(&d, true, 4650, 100, false);
    assert(!d.strong && d.backlight_pct == 55);
    revc_dock_tick(&d, true, 4650, 100, false);
    assert(d.strong && d.backlight_pct == 56);
    for (int n = 0; n < 20; ++n) revc_dock_tick(&d, true, 4550, 100, false);
    assert(d.strong && d.backlight_pct == 75);
    for (int n = 0; n < 11; ++n) revc_dock_tick(&d, true, 4650, 100, true);
    assert(d.buzzer && d.backlight_pct == 25);
    revc_dock_tick(&d, true, 4549, 100, false);
    assert(!d.strong && !d.buzzer);
    for (int n = 0; n < 10; ++n) {
        revc_dock_tick(&d, true, 4200, 100, true);
        assert(!d.buzzer && d.backlight_pct == 5);
    }
    revc_dock_tick(&d, true, 4300, 100, true);
    assert(d.buzzer && d.backlight_pct == 5);
    revc_dock_tick(&d, true, 4300, 100, false);
    assert(!d.buzzer && d.backlight_pct == 6);
    revc_dock_tick(&d, true, 4300, 100, true);
    assert(!d.buzzer);
    revc_dock_tick(&d, true, 4199, 100, true);
    assert(!d.ready && !d.buzzer && !d.backlight_pct);
    for (int n = 0; n < 100; ++n) revc_dock_tick(&d, true, 4600, 5, true);
    assert(d.ready && d.buzzer && d.backlight_pct == 5);
    revc_dock_tick(&d, true, 5501, 100, true);
    assert(!d.ready && !d.buzzer && !d.backlight_pct);
    puts("PASS host logic only. Qualification, start delay, ramp, voltage hysteresis, dim before beep, dropout and recovery.");
}
