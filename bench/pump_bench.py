#!/usr/bin/env python3
"""Pump bench test: Raspberry Pi 5, relay channel K1 (active low) on GPIO27 (pin 13).

See PROTOCOL_PUMP_2027-01-01.md. Usage:
  python3 pump_bench.py run
  python3 pump_bench.py resume pump_YYYYmmdd_HHMMSS.csv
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


def read_rows(path, plan):
    """Logged (set_s, mL) pairs of an unfinished run; they must match the planned order."""
    with open(path, newline="") as f:
        lines = [x for x in f if not x.startswith("#")]
    rows = []
    for i, r in enumerate(csv.DictReader(lines)):
        if i >= len(plan) or (int(r["trial"]), int(r["set_s"])) != plan[i]:
            sys.exit("Log does not match the planned order: " + path)
        rows.append((int(r["set_s"]), float(r["ml"])))
    return rows


def main():
    args = sys.argv[1:]
    resume = len(args) == 2 and args[0] == "resume"
    if args != ["run"] and not resume:
        sys.exit(__doc__)
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, stop)
    with open(os.path.abspath(__file__), "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    relay(False)
    plan = [(trial, d) for trial in range(1, N_TRIALS + 1) for d in DURATIONS_S]
    if resume:
        name = args[1]
        rows = read_rows(name, plan)
        if len(rows) == len(plan):
            sys.exit("This run is already complete: " + name)
        print("%d of %d measurements logged in %s. Same pump, adapter, tube, outlet height and containers." % (len(rows), len(plan), name))
    else:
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
    with open(name, "a" if resume else "x", newline="") as f:
        if resume:
            f.write("# resumed %s after %d measurements, script_sha256=%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), len(rows), sha))
        else:
            f.write("# script_sha256=%s\n" % sha)
            for k, v in setup.items():
                f.write("# %s=%s\n" % (k, v))
        w = csv.writer(f)
        if not resume:
            w.writerow(["time", "set_s", "trial", "on_s", "ml"])
        f.flush()
        try:
            for trial, d in plan[len(rows):]:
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
            f.write("# INTERRUPTED: run not complete\n")
            sys.exit("\nInterrupted. To continue: python3 pump_bench.py resume " + name)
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
