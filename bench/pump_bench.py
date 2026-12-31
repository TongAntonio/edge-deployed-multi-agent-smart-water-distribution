#!/usr/bin/env python3
"""Pump bench test: Raspberry Pi 5, relay channel K1 (active low) on GPIO27 (pin 13).

See PROTOCOL_PUMP_2027-01-01.md. Usage: python3 pump_bench.py run
"""
import csv
import datetime
import hashlib
import os
import signal
import statistics
import subprocess
import sys
import time

PIN = "27"
DURATIONS_S = (2, 5, 10)
N_TRIALS = 10
DRAIN_S = 5


def relay(on):
    subprocess.run(["pinctrl", "set", PIN, "op", "dl" if on else "dh"], check=True)


def stop(signum, frame):
    raise KeyboardInterrupt


def ask_ml():
    while True:
        try:
            g = float(input("  Water volume in mL: "))
        except ValueError:
            g = -1
        if 0 <= g < 5000:
            return g
        print("  Enter a number from 0 to 4999.")


def main():
    if sys.argv[1:] != ["run"]:
        sys.exit(__doc__)
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, stop)
    with open(os.path.abspath(__file__), "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    relay(False)
    setup = {
        "pump": input("Pump (label/model): "),
        "adapter": input("Adapter (volts, amps): "),
        "measure": input("Measuring cup/cylinder (size, smallest mark in mL): "),
        "tube": input("Tube inner diameter and length: "),
        "lift": input("Outlet height above water fill mark, cm: "),
        "water": input("Water and room temperature: "),
    }
    name = "pump_%s.csv" % datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rows = []
    with open(name, "x", newline="") as f:
        f.write("# script_sha256=%s\n" % sha)
        for k, v in setup.items():
            f.write("# %s=%s\n" % (k, v))
        w = csv.writer(f)
        w.writerow(["time", "set_s", "trial", "on_s", "ml"])
        try:
            for trial in range(1, N_TRIALS + 1):
                for d in DURATIONS_S:
                    input("Trial %d, %d s. Refill to mark, empty the measure, then Enter." % (trial, d))
                    try:
                        t0 = time.monotonic()
                        relay(True)
                        time.sleep(d)
                    finally:
                        relay(False)
                    on_s = time.monotonic() - t0
                    time.sleep(DRAIN_S)
                    g = ask_ml()
                    w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), d, trial, "%.3f" % on_s, g])
                    f.flush()
                    rows.append((d, g))
        except KeyboardInterrupt:
            f.write("# INTERRUPTED: not data\n")
            sys.exit("\nInterrupted. Log kept: " + name)
        finally:
            relay(False)
    for d in DURATIONS_S:
        g = [y for x, y in rows if x == d]
        print("%2d s: mean %.1f mL, sd %.1f, min %.1f, max %.1f" % (d, statistics.mean(g), statistics.stdev(g), min(g), max(g)))
    fit = statistics.linear_regression([x for x, _ in rows], [y for _, y in rows])
    print("fit: mL = %.2f * seconds + %.2f" % (fit.slope, fit.intercept))
    print("log:", name)


if __name__ == "__main__":
    main()
