Camera speeds
=============

Frame rates measured on this bench with `asi_source`, camera only (no tracker,
DAC or mirror). Each is the settled rate that `asi_source` logs over 2000 frames.
A loop with a tracker and DAC can run at the camera's rate or slower, never
faster. The calibration measures the real loop rate, so nothing here has to be
copied into a profile.

ASI662MM, 2026-12-23
--------------------

Serial `221a0c011a020900`, 1920x1080, 2.9 um pixels. Gain 100, bandwidth 100,
`high_speed` 1, ZWO library 1.41, run through the aylp_fsm plugin.
**Connected at USB 2 speed (480 Mb/s).**

| frame | exposure | rate |
| --- | --- | --- |
| 32x32 | 50 us | 1334 Hz |
| 32x32 | 200 us | 1334 Hz |
| 64x64 | 200 us | 990 Hz |
| 128x128 | 200 us | 653 Hz |
| 192x192 | 200 us | 487 Hz |
| 256x256 | 200 us | 388 Hz |
| 256x256 | 1000 us | 388 Hz |
| 384x384 | 1000 us | 276 Hz |

These fit `period = 0.49 ms + 8.15 us x rows`, which is the sensor's own row time
(ZWO gives 107.6 frames/s at full frame, about the same per row). So the number
of rows sets the speed at these sizes, not the exposure or the USB connection.
Two things follow from that but were not measured: USB 3 should not change these
rates, and a wide but short frame should be as fast as a small square one.

No frame was dropped or stalled. With no beam, full frame at gain 100 (room lights
on, no cover), the median level was:

| exposure | median | brightest pixel |
| --- | --- | --- |
| 200 us | 4.5 | 6 |
| 1 ms | 8 | 10 |
| 5 ms | 25 | 30 |
| 20 ms | 92.5 | 104 |

The longer exposures show soft horizontal bands, most likely the room lights
flickering. The beam finder correctly reported no beam.

ASI183MM, 2026-12-23
--------------------

Serial `09178f0f23010900`, 5496x3672, 2.4 um pixels. Same settings and also
**at USB 2 speed**.

| frame (width x height) | exposure | rate |
| --- | --- | --- |
| 32x32, 40x40, 48x48, 48x64 | 200 us | no frames: use a width of 56 or more |
| 64x16 | 200 us | 1280 Hz |
| 64x32, 128x32 | 200 us | 1045 Hz |
| 56x64, 64x64, 256x64, 384x64 | 200 us | 764 Hz |
| 128x128 | 200 us | 497 Hz |
| 192x192 | 200 us | 368 Hz |
| 256x256 | 200 us, 1000 us | 292 Hz |
| 384x384 | 1000 us | 207 Hz |
| 5496x3672 (full) | 200 us, 5 ms | 1.9 Hz |

These fit `period = 0.6 ms + 11.0 us x rows`. The width makes no difference up to
384, so a wide but short frame is as fast as a small square one. The full frame
is limited by USB 2 (20 MB per frame): it needs `stall_timeout_ms` above 1000,
which the beam finder now sets, and it makes a spiral search take minutes.

At 200 us the room lights, which flicker, show as horizontal stripes about 133
rows apart, some 7 counts above the background. The beam finder removes them, but
switch such lights off or cover the camera before calibrating a dim beam.

ASI290MM, 2026-07 and 2026-08
-----------------------------

Loop rates from the earlier bench records, for comparison. Exposures differ and
the USB speed was not recorded. See [steering_bench_history.md](steering_bench_history.md)
and [the 2026-08-13 session](notes/steering-pulsed-session-2026-08-13.md).

| frame | exposure | rate |
| --- | --- | --- |
| 32x32 | 50 us | 3788 Hz |
| 64x64 | 400 us | 2310 Hz |
| 112x112 | 400 us | 1457 Hz |
| 384x384 | 1000 us | 471 Hz |
