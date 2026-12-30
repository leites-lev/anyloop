"""PROVISIONAL: the loop delay for any frame size and exposure, from a few tests.

A voltage only shows in frames whose exposure starts after it reached the mirror, so
the delay moves in steps of a frame. What decides it is the age of a voltage when the
mirror has moved, counted from the start of the exposure that it answers:

    age = exposure + A x frame time + work + B

A is the readout and buffering of the camera and its driver, in frames. The work is what
the tracker takes for one frame: anyloop reports it, and it is less for a small frame.
B is the fixed time of USB, DAC and mirror. The mirror then settles with a time constant.
The delay is 1 frame, plus the part of each later exposure that is over by then.

A and B cannot be seen in one ordinary delay test, because the delay stays the same
until the age reaches the next frame. So the tests add a known wait before the DAC and
look for the wait where the delay moves. Two frame sizes tell A from B. The formula
must then predict tests that it was not made from: a small frame and another exposure.

PROVISIONAL, because it has only been tried on a simulated bench.
"""
import json
import math

import numpy as np

import host

PATH = host.ROOT / "delay_model.json"
STATUS = ("PROVISIONAL: tried only on a simulated bench. Compare it with a real "
          "calibration before relying on it.")
AXES = ("x", "y")
NOISE = 0.05          # frames: how well one test measures the delay
JITTER_MS = 0.07      # how much the work of the software varies from run to run
SURE = 0.2            # frames: a less certain answer than this has to be measured
WORST_MISS = 0.2      # frames: a test that the formula misses by more rejects it
LONGEST_WAIT = 0.85   # of a frame, for the wait and the work together
WINDOW = 243          # pixels: the largest window that center_of_mass chooses
ROW_LIMITED = 0.9     # a longer exposure than this much of a frame slows the camera


def delay_frames(age, frame_ms, exposure_ms, lag):
    """The delay in frames of a voltage that has reached the mirror at this age."""
    total = 1.0
    for number in range(1, 16):
        start = number * frame_ms
        end = start + exposure_ms
        moving = np.maximum(start, age)
        late = np.exp(-(moving - age) / lag) - np.exp(-np.maximum(end - age, 0) / lag)
        unseen = np.clip(age, start, end) - start + np.where(end > age, lag * late, 0)
        total = total + unseen / exposure_ms
    return total


class Belief:
    """What the tests of one axis allow for A, B and the time constant."""
    A = np.arange(0, 3.001, 0.02)
    B = np.arange(0, 4.001, 0.025)
    LAG = np.geomspace(0.02, 2, 14)

    def __init__(self, log_a=None):
        self.a, self.b, self.lag = (grid.ravel() for grid in np.meshgrid(
            self.A, self.B, self.LAG, indexing="ij"))
        self.log = np.zeros(self.a.size) if log_a is None else np.repeat(
            log_a, self.B.size * self.LAG.size)

    def expect(self, frame_ms, exposure_ms, busy_ms):
        """busy_ms is the work of the software and the added wait."""
        return delay_frames(exposure_ms + self.a * frame_ms + self.b + busy_ms,
                            frame_ms, exposure_ms, self.lag)

    def weight(self):
        weight = np.exp(self.log - self.log.max())
        return weight / weight.sum()

    def add(self, point):
        miss = (self.expect(point["frame_ms"], point["exposure_us"] / 1000, point["wait_ms"] + point["work_ms"])
                - point["delay"]) / NOISE
        self.log = self.log - 0.5 * miss**2
        keep = self.log > self.log.max() - 25    # the rest only costs time
        self.a, self.b, self.lag, self.log = (
            values[keep] for values in (self.a, self.b, self.lag, self.log))

    def guess(self, *settings):
        """(mean, standard deviation) of the delay at these settings."""
        expected, weight = self.expect(*settings), self.weight()
        mean = (expected * weight).sum()
        return mean, math.sqrt((weight * (expected - mean)**2).sum())

    def log_a(self):
        """The log probability of each A, over every B and time constant."""
        found = np.bincount(np.rint(self.a / 0.02).astype(int), self.weight(), self.A.size)
        return np.log(found + 1e-12)


def learn(measure, known, frames, small, exposure_us, other_exposure_us, say=print):
    """Choose and run the tests. Returns the formula as a dictionary.

    measure(axis, frame, exposure_us, wait_ms) runs one test and returns a point, or
    None if the wait was too long for the loop. known holds the points that the
    calibration has already measured. frames is [first, larger]; small is the smallest
    frame the beam fits in, or None.
    """
    points, beliefs, log_a = list(known), {}, None
    frame_ms = {point["frame"]: point["frame_ms"] for point in points}

    def work(frame):
        return max(point["work_ms"] for point in points if point["frame"] == frame)

    def waits(frame):
        most = max(0.0, LONGEST_WAIT * frame_ms[frame] - work(frame))
        return [round(float(wait), 3) for wait in np.linspace(0, most, 17)]

    def test(axis, frame, exposure, wait):
        point = measure(axis, frame, exposure, wait)
        if point is None:
            return None
        frame_ms.setdefault(frame, point["frame_ms"])
        points.append(point)
        say(f"[delay model] {axis}, {frame} px, {exposure:g} us, wait {wait:.2f} ms: "
            f"{point['delay']:.3f} frames at {1000 / point['frame_ms']:.0f} Hz, "
            f"{point['work_ms']:.2f} ms of work")
        return point

    for axis in AXES:
        belief = beliefs[axis] = Belief(log_a)
        for point in known:
            if point["axis"] == axis:
                belief.add(point)
        for frame, most in zip(frames, (6, 5) if axis == "x" else (5, 2)):
            if frame not in frame_ms:
                belief.add(test(axis, frame, exposure_us, 0.0))
            for _ in range(most):
                # The wait whose result is the least certain teaches the most.
                choices = waits(frame)
                doubt = [belief.guess(frame_ms[frame], exposure_us / 1000, wait + work(frame))[1]
                         for wait in choices]
                if max(doubt) < NOISE:
                    break
                wait = choices[int(np.argmax(doubt))]
                point = test(axis, frame, exposure_us, wait)
                if point is None:
                    break
                belief.add(point)
        log_a = belief.log_a()

    # Now it has to predict what it was not made from.
    checks = []

    def check(axis, frame, exposure, wait):
        point = test(axis, frame, exposure, wait)
        if point is None:
            return
        mean, doubt = beliefs[axis].guess(point["frame_ms"], exposure / 1000,
                                          wait + point["work_ms"])
        checks.append({"axis": axis, "frame": frame, "exposure_us": exposure, "wait_ms": wait,
                       "predicted": round(mean, 3), "measured": round(point["delay"], 3)})
        say(f"[delay model] check: it predicted {mean:.3f} +/- {doubt:.3f} frames")
        if abs(mean - point["delay"]) > WORST_MISS + 2 * doubt:
            raise SystemExit(f"the formula predicts {mean:.2f} frames at {frame} px and "
                             f"{exposure:g} us, but {point['delay']:.2f} were measured")

    if other_exposure_us:
        ms, busy = frame_ms[frames[0]], work(frames[0])
        change = [abs(beliefs["x"].guess(ms, other_exposure_us / 1000, wait + busy)[0]
                      - beliefs["x"].guess(ms, exposure_us / 1000, wait + busy)[0])
                  for wait in waits(frames[0])]
        check("x", frames[0], other_exposure_us, waits(frames[0])[int(np.argmax(change))])
    if small:
        for axis in AXES:
            check(axis, small, exposure_us, 0.0)
    for point in points[len(points) - len(checks):]:
        beliefs[point["axis"]].add(point)

    # A is the camera's, so both axes share it. y started from what x said about it.
    log_a = beliefs["y"].log_a()
    chance = np.exp(log_a - log_a.max())
    random = np.random.default_rng(0)
    samples = []
    for number in random.choice(chance.size, 200, p=chance / chance.sum()):
        sample = [Belief.A[number]]
        for axis in AXES:
            belief = beliefs[axis]
            near = np.abs(belief.a - sample[0])
            weight = belief.weight() * (near < near.min() + 0.001)
            chosen = random.choice(weight.size, p=weight / weight.sum())
            sample += [belief.b[chosen], belief.lag[chosen]]
        samples.append([round(float(value), 4) for value in sample])
    model = {"samples_A_Bx_lagx_By_lagy": samples, "frame_time": solve_frame_time(frame_ms),
             "work_ms": {str(frame): round(float(np.median([
                 point["work_ms"] for point in points if point["frame"] == frame])), 4)
                 for frame in sorted(frame_ms)},
             "exposure_us": exposure_us, "checks": checks, "points": points}
    for point in points:
        mean, _ = guess(model, point["axis"], point["frame_ms"], point["exposure_us"] / 1000,
                        point["wait_ms"] + point["work_ms"])
        if abs(mean - point["delay"]) > WORST_MISS:
            raise SystemExit(f"no formula fits all the tests: {point['axis']} at {point['frame']} px"
                             f" with a {point['wait_ms']:.2f} ms wait measured "
                             f"{point['delay']:.2f} frames, not {mean:.2f}")
    return model


def solve_frame_time(frame_ms):
    """The frame time is a straight line in the number of rows."""
    sizes = sorted(frame_ms)
    slope, base = np.polyfit(sizes, [frame_ms[size] for size in sizes], 1)
    worst = max(abs((base + slope * size) / frame_ms[size] - 1) for size in sizes)
    if worst > 0.03 or slope <= 0:
        raise SystemExit("the camera's frame time does not follow the number of rows ("
                         + ", ".join(f"{size} px: {frame_ms[size]:.3f} ms" for size in sizes)
                         + ")")
    return {"base_ms": float(base), "row_ms": float(slope)}


def rows_ms(model, frame):
    """How long the camera needs to read a frame of this many rows."""
    return model["frame_time"]["base_ms"] + model["frame_time"]["row_ms"] * frame


def work_ms(model, frame):
    """The work for a frame: in proportion to its pixels, up to the tracker's window."""
    pixels = [min(int(size), WINDOW)**2 for size in model["work_ms"]]
    work = list(model["work_ms"].values())
    wanted = min(frame, WINDOW)**2
    if wanted < pixels[0]:
        return work[0] * wanted / pixels[0]
    return float(np.interp(wanted, pixels, work))


def guess(model, axis, frame_ms, exposure_ms, busy_ms, readout_ms=None):
    """(delay in frames, how unsure that is) from a saved formula."""
    samples = np.array(model["samples_A_Bx_lagx_By_lagy"])
    b, lag = (samples[:, 1], samples[:, 2]) if axis == "x" else (samples[:, 3], samples[:, 4])
    age = exposure_ms + samples[:, 0] * (readout_ms or frame_ms) + b + busy_ms
    found = delay_frames(age, frame_ms, exposure_ms, lag)
    low, high = np.quantile(found, (0.05, 0.95))
    early, late = (delay_frames(age + change, frame_ms, exposure_ms, lag).mean()
                   for change in (-JITTER_MS, JITTER_MS))
    return float(found.mean()), float(math.hypot((high - low) / 2, (late - early) / 2))


def predict(model, frame, exposure_us, frame_ms=None, work=None):
    """The delay at any frame size and exposure: {"frame_ms", "x", "y", "unsure"}.

    frame_ms is the measured frame time. It is only needed when the exposure is so
    long that it slows the camera. work is the tracker's measured time, if there is one.
    """
    readout, exposure_ms = rows_ms(model, frame), exposure_us / 1000
    if frame_ms is None:
        if exposure_ms > ROW_LIMITED * readout:
            raise ValueError("this exposure slows the camera, so its frame time has to be "
                             "measured")
        frame_ms = readout
    if work is None:
        work = work_ms(model, frame)
    result = {"frame_ms": frame_ms, "unsure": 0.0}
    for axis in AXES:
        mean, unsure = guess(model, axis, frame_ms, exposure_ms, work)
        if frame_ms > 1.03 * readout:
            # Does the buffering take a frame time, or only the time to read the rows? The
            # tests cannot tell, because these are the same at a shorter exposure.
            other, more = guess(model, axis, frame_ms, exposure_ms, work, readout)
            mean, unsure = (mean + other) / 2, max(unsure, more) + abs(mean - other) / 2
        result[axis] = mean
        result["unsure"] = max(result["unsure"], unsure)
    return result


def gain_for(gain, exposure_us, new_exposure_us):
    """The camera gain that keeps the picture as bright. ZWO gain is in 0.1 dB."""
    return round(gain - 200 * math.log10(new_exposure_us / exposure_us))


def bench():
    """What the formula belongs to: it is wrong for another camera or DAC board."""
    found = {}
    for name, keys in (("camera", ("camera_name", "camera_serial")), ("dac", ("board",))):
        try:
            saved = json.loads((host.ROOT / f"{name}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        found.update({key: saved.get(key) for key in keys})
    return found


def load(settings):
    """The saved formula, or SystemExit if there is none for this bench and settings."""
    how = f"Measure it with: bash {host.ROOT}/calibrate.sh dc --delay-model"
    try:
        model = json.loads(PATH.read_text(encoding="utf-8"))
        wrong = [key for key, value in {**bench(), **settings}.items()
                 if value != {**model["bench"], **model["settings"]}[key]]
        model["samples_A_Bx_lagx_By_lagy"]
    except (OSError, ValueError, KeyError):
        raise SystemExit(f"there is no saved delay on this bench. {how}") from None
    if wrong:
        raise SystemExit(f"the saved delay is for a different {', '.join(wrong)}. {how}")
    return model
