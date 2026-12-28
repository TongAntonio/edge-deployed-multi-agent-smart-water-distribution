#!/usr/bin/env python3
"""E18-D80NK bench test: Raspberry Pi 5 + rpi-lgpio, real sensor, no cabinet.

Wiring: brown=3.3V (header pin 17, not the 5 V rail), blue=GND, black -> 10k series -> header pin 11 (GPIO17),
internal pull-up enabled. Output LOW = object detected.

Usage:
  python3 e18_bench.py check   # live state for 10 s, smoke test only
  python3 e18_bench.py run     # 3 distances x 20 trials, cup present and absent
"""
import datetime
import hashlib
import os
import sys
import time

import RPi.GPIO as GPIO

PIN = 17
DISTANCES_CM = (5, 10, 15)
N_TRIALS = 20
SAMPLES = 20
SAMPLE_GAP_S = 0.05
LABEL = "E18-D80NK, Raspberry Pi 5 + rpi-lgpio, bench test, real sensor, no cabinet"


def count_low():
    low = 0
    for _ in range(SAMPLES):
        low += GPIO.input(PIN) == 0
        time.sleep(SAMPLE_GAP_S)
    return int(low)


def script_hash():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def board_model():
    try:
        with open("/proc/device-tree/model", "rb") as f:
            return f.read().replace(b"\x00", b"").decode().strip()
    except OSError:
        return "unknown"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("check", "run"):
        print(__doc__)
        sys.exit(1)
    mode = sys.argv[1]
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    time.sleep(0.5)
    try:
        if mode == "check":
            for _ in range(20):
                print("detected" if GPIO.input(PIN) == 0 else "clear")
                time.sleep(0.5)
            print("Smoke test only, not data.")
            return
        run()
    finally:
        GPIO.cleanup()


def run():
    cup = input("Cup used (material, colour, size): ").strip() or "not given"
    light = input("Lighting (e.g. room light, window): ").strip() or "not given"
    outdir = os.path.expanduser("~/bench_results")
    os.makedirs(outdir, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(outdir, "e18_run_%s.csv" % stamp)
    sha = script_hash()
    res = {d: {"present": [], "absent": []} for d in DISTANCES_CM}
    interrupted = False
    with open(path, "w") as f:
        f.write("# %s\n" % LABEL)
        f.write("# board=%s kernel=%s\n" % (board_model(), os.uname().release))
        f.write("# cup=%s\n# lighting=%s\n" % (cup, light))
        f.write("# sensor_supply=3.3V (header pin 17), below the 5 V rating\n")
        f.write("# trials=%d samples=%d gap_s=%s\n" % (N_TRIALS, SAMPLES, SAMPLE_GAP_S))
        f.write("# script_sha256=%s\n" % sha)
        f.write("time_iso,distance_cm,trial,phase,low_samples,samples,detected\n")
        try:
            for d in DISTANCES_CM:
                for i in range(1, N_TRIALS + 1):
                    for phase, ask in (
                            ("present", "put the cup at %d cm, hands away" % d),
                            ("absent", "remove the cup")):
                        input("[%d cm, trial %d/%d] %s, then press Enter" % (d, i, N_TRIALS, ask))
                        low = count_low()
                        det = int(low > SAMPLES // 2)
                        res[d][phase].append(low)
                        now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
                        f.write("%s,%d,%d,%s,%d,%d,%d\n" % (now, d, i, phase, low, SAMPLES, det))
                        f.flush()
                        print("   %s (%d/%d samples low)" % (
                            "DETECTED" if det else "clear", low, SAMPLES))
        except (KeyboardInterrupt, EOFError):
            interrupted = True
            print()
        lines = []
        if interrupted:
            lines.append("INTERRUPTED: run incomplete, not data (keep this log)")
        for d in DISTANCES_CM:
            p, a = res[d]["present"], res[d]["absent"]
            mixed = sum(0 < x < SAMPLES for x in p + a)
            lines.append("%2d cm: detected %d/%d with cup | false detections %d/%d without | mixed %d" % (
                d, sum(x > SAMPLES // 2 for x in p), len(p),
                sum(x > SAMPLES // 2 for x in a), len(a), mixed))
        for ln in lines:
            f.write("# SUMMARY %s\n" % ln)
    print("\n".join(lines))
    print("Log saved: %s\nScript sha256: %s" % (path, sha))


if __name__ == "__main__":
    main()
