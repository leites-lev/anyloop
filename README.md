anyloop
=======

Simple, extensible, plugin-based feedback loop software, with a primary focus on
supporting adaptive optics applications.

For now, anyloop aims to support:

- Linux (though it may be compatible with other POSIX systems)
- x86-64 and AArch64
- GCC and Clang

Anyloop is subject to the terms of the Mozilla Public License, version 2.0. If a
copy of the MPL was not distributed with this repository, you can obtain one at
<http://mozilla.org/MPL/2.0/>.


Installing
----------

On Ubuntu or Debian, download the setup file and run it:

```sh
wget https://raw.githubusercontent.com/leites-lev/anyloop/main/Setup/setup_anyloop.sh
bash setup_anyloop.sh
```

It downloads this full repo to `~/anyloop_levfork/anyloop` (or the folder you
add to the command) and opens a setup wizard. From an existing checkout, run
`bash Setup/setup_anyloop.sh` instead.

To add only the fast steering mirror devices to the main anyloop, use the
[aylp_fsm plugin](https://github.com/bnl-lab4/aylp_fsm) instead.

To install by hand:

You will need the following packages to compile and run anyloop from source:

- meson
- pkgconf
- json-c
- gsl

For example:

```sh
# archlinux (TODO: AUR package)
sudo pacman -S --asdeps meson pkgconf json-c gsl
# alpine
doas pkg add meson pkgconf json-c json-c-dev gsl gsl-dev
# raspbian
sudo apt install meson pkgconf libjson-c5 libjson-c-devel libgsl25 libgsl-devel
```

Once you have satisfied dependencies, build anyloop with meson:

```sh
meson setup build
meson compile -C build
sudo meson install -C build
```

If you drive the parallel-port DAC, say once which board you have. This writes
`dac.json` in the repo (git ignores it), and `parport_dac` won't start without
it:
```sh
bash choose_dac.sh 4channel     # DAC81404 EVM
bash choose_dac.sh 2channel     # dual DAC81401 board
```

and which PCIe card drives it (writes `pcie.json`):

```sh
bash choose_pcie.sh             # lists the connected cards
```

and which camera (writes `camera.json`; recalibrate after changing it):

```sh
bash choose_camera.sh           # lists the connected ZWO cameras
```

`Setup/setup_anyloop.sh` asks for all three in the setup wizard.


Calibrating
-----------

Steering stays off until it is calibrated on your bench: `fsp` refuses to start
while a profile says `"uncalibrated"`. **Calibrating moves the mirror**, by up to
1 V each way. The setup wizard offers it at the end, or run it yourself:

```sh
bash calibrate.sh
```

It asks which beam you use, picks the frame size that contains the beam, checks
that the beam is usable, measures the gain (K) and the loop delay of each axis,
and saves them to the steering profiles only if every test passes. It always parks the mirror at 0 V at the end, even if you stop
it with Ctrl-C. Calibrate again if the beam, camera or DAC changes.

If the beam is off the camera, or cut off by its edge, use:

```sh
bash calibrate.sh dc --center
```

This searches for the beam with the mirror, **by up to 10 V each way**, and
steering then starts at the smallest voltage that brings the whole beam onto the
camera. Without it steering starts at 0 V, and the loop itself corrects a small
offset.

**Provisional: a saved delay for any frame size and exposure.** The delay depends on
both, so changing either normally means measuring it again. This also finds the
formula behind it, in about 15 more minutes, and saves it to `delay_model.json` (git
ignores it):

```sh
bash calibrate.sh dc --delay-model
```

After that, a calibration can use it instead of the delay tests, for the frame size
that it picks or for the one you give. Any beam can use it, as long as the camera, DAC
and mirror stay the same:

```sh
bash calibrate.sh dc --saved-delay
bash calibrate.sh dc --saved-delay --frame 96 --exposure 100
```

or you can change only the size or exposure of a beam that is already calibrated.
Nothing moves:

```sh
bash calibrate.sh dc --change --frame 96
```

The setup wizard has the same choices; `bash calibrate.sh --window` opens it on that
page. The frame must still hold the beam. A new voltage only shows in the next whole
frame, so the delay moves in steps: next to a step it is measured instead, or the
change is refused. This has only been tried on a simulated bench, so compare it with a
measured delay before relying on it. `delay_model.py` explains the formula.

`fsp` can also estimate the delay itself (`"auto"`), but that has not been
validated on the bench and is off in every profile.



Uninstalling
------------

Soon, anyloop will at least be an AUR package so those using Archlinux can
simply uninstall via pacman. If you installed with meson, manually wipe the
`/opt/anyloop` directory and the binary at the path returned by `which anyloop`.


How it works
------------

Inspired by multimedia frameworks like [PipeWire] and [GStreamer], anyloop
implements a [pipeline]. Unlike those more complex frameworks, anyloop is much
simpler and more generic. *Devices* (elements of the pipeline) are arranged and
processed linearly, each of them reading and writing to the data currently in
the pipeline *state*.

See [conf.md] for documentation on how to configure anyloop's pipeline, and
[devices.md] for information on how devices work.


[PipeWire]: https://pipewire.org
[GStreamer]: https://gstreamer.freedesktop.org
[pipeline]: https://en.wikipedia.org/wiki/Pipeline_(computing)
[conf.md]: doc/conf.md
[devices.md]: doc/devices.md

