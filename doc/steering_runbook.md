Steering runbook
================

Every profile in `contrib/steering/configurations/` carries the four steps at
the top of the file, in order. This is what they mean.

For a new beam the whole sequence is: `--on`, gain test, check the fit, run.
Nothing else needs editing: `center_of_mass` measures its own threshold, gates and
window at startup, and the calibration writes the rest.

1. Isolate cores
----------------

None

2. Calibrate for a new beam
---------------------------

**This moves the mirror**, by up to 1 V each way:

```sh
bash calibrate.sh dc     # or 1000hz_20pct, 100hz_80pct, 1hz_20pct
```

It copies the profile's own camera and tracker settings into the test configs,
finds the beam, picks the frame size that contains it, checks it, then measures K
and the delay of each axis. Nothing is
saved unless every test passes, and the mirror is parked at 0 V at the end
however the run ends.

- **K** goes to every profile, converted to that profile's frame size.
- **The starting voltage** (`parport_dac`'s `offset`) goes to every profile. It is
  0 V, and the loop corrects a small offset itself, unless you add `--center`. That
  is for a beam that is off the camera or cut off by its edge: it searches with
  `spiral_search` up to 4 V, then 9 V, and keeps the smallest voltage that brings
  the whole frame onto the sensor. `run_steering.py` holds that voltage before it
  crops the camera. Calibrating again without `--center` puts it back to 0 V.
- **The direction** of each axis (the sign of the DAC `scale`) goes to every profile.
- **The delay, `fs` and `gap_trip`** go only to profiles with the same camera
  timing (exposure, bandwidth, readout mode), which also take the new frame size. So
  `1000hz_20pct` also covers `steering_par_fsp.json`, while the DC, 100 Hz
  and 1 Hz profiles each need their own run. Set the beam to continuous for `1hz_20pct`.

A profile that has not been calibrated says `"uncalibrated"`, and `fsp` refuses to
start with it.

3 and 4. Run
------------

`run_steering.py` parks the FSM and runs the ROI recenter pass before starting
(a no-op while the ROI is self-sizing), then launches the loop pinned and
realtime. `run_steering_recorded.sh` does the same and preserves the run's
outputs, config and console log under `data/steering_runs/`.

What is *not* automatic
-----------------------

- **After moving the camera, mirror or DAC wiring, calibrate again.** Any of these
  can reverse the direction the beam moves. The calibration measures it and sets
  the sign of `parport_dac`'s `scale` in every profile (`K` is always positive); it
  prints `REVERSED` when a sign changed. Steering with an old sign pushes the beam
  away from centre until it hits the voltage limit.
- **`"auto"` delay is off.** `fsp` can model the delay itself (`exposure/2 + 2.5
  frames`, from this bench's Bode fits on the ASI290MM), but that has not been
  validated in a steering run. The calibration's measured number is used instead.
