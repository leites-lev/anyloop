#!/usr/bin/env python3
"""PROVISIONAL: calculate the loop delay for any frame size and exposure.

    python3 contrib/calibration-scripts/tools/calculate_delay.py dc
    python3 contrib/calibration-scripts/tools/calculate_delay.py dc --frame 128 --exposure 100
    ... --write     steer with them from now on: saves them, and the delay, to the profile

It uses the formula that this saved on this bench: bash calibrate.sh dc --delay-model
The mirror does not move, and no beam is needed. The camera is only used if the
exposure is long enough to slow it. The mirror's gain is not calculated, so --write
needs a profile that was calibrated with the present mirror, camera and distance.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True
import delay_model    # noqa: E402
import host    # noqa: E402
import run_calibration_suite as suite    # noqa: E402

BEAMS = ("dc", "1000hz_20pct", "100hz_80pct", "1hz_20pct")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("beam", choices=BEAMS)
    parser.add_argument("--frame", type=int, help="square frame size in pixels")
    parser.add_argument("--exposure", type=int, help="exposure in microseconds")
    parser.add_argument("--write", action="store_true", help="save it to the profile")
    args = parser.parse_args()
    suite.check_size(args.frame, args.exposure)

    path = host.ROOT / f"contrib/steering/configurations/run_{args.beam}.json"
    if args.write:
        suite.use_saved_delay(path, args.frame, args.exposure)
        return
    config = json.loads(path.read_text(encoding="utf-8"))
    camera = suite.camera_device(config)["params"]
    frame, exposure = args.frame or camera["height"], args.exposure or camera["exposure"]
    delay = suite.saved_delay(config, frame, exposure)
    print(f"PROVISIONAL calculated delay, {frame}x{frame} px at {exposure} us, "
          f"{1000 / delay['frame_ms']:.0f} Hz:")
    for axis in delay_model.AXES:
        print(f"  {axis}: {delay[axis] * delay['frame_ms']:.3f} ms = {delay[axis]:.3f} frames")
    if delay["unsure"] > delay_model.SURE:
        print(f"WARNING: this is close to a jump, and could be {delay['unsure']:.2f} frames off")


if __name__ == "__main__":
    main()
