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
FIELDS = ["time", "set_s", "trial", "on_s", "ml", "pump_ran", "rerun"]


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


def ask_yn(prompt):
    while True:
        a = input(prompt).strip().upper()
        if a in ("Y", "N"):
            return a
        print("  Type Y or N.")


def read_rows(path, plan):
    """Every logged attempt of a run, and how many planned measurements are finished."""
    with open(path, newline="") as f:
        lines = [x for x in f if not x.startswith("#")]
    reader = csv.DictReader(lines)
    if reader.fieldnames != FIELDS:
        sys.exit("This log was made by an older script and cannot be continued: " + path)
    rows, done = [], 0
    for r in reader:
        if done >= len(plan) or (int(r["trial"]), int(r["set_s"])) != plan[done]:
            sys.exit("Log does not match the planned order: " + path)
        rows.append((int(r["set_s"]), float(r["ml"]), r["pump_ran"]))
        if r["rerun"] != "Y":
            done += 1
    return rows, done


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
        rows, done = read_rows(name, plan)
        if done == len(plan):
            sys.exit("This run is already complete: " + name)
        print("%d of %d measurements finished in %s. Same pump, adapter, tube, outlet height and containers." % (done, len(plan), name))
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
        rows, done = [], 0
    with open(name, "a" if resume else "x", newline="") as f:
        if resume:
            f.write("# resumed %s after %d measurements, script_sha256=%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), done, sha))
        else:
            f.write("# script_sha256=%s\n" % sha)
            for k, v in setup.items():
                f.write("# %s=%s\n" % (k, v))
        w = csv.writer(f)
        if not resume:
            w.writerow(FIELDS)
        f.flush()
        try:
            while done < len(plan):
                trial, d = plan[done]
                input("Trial %d, %d s. Refill to mark, empty the measure, then Enter." % (trial, d))
                try:
                    t0 = time.monotonic()
                    relay(True)
                    time.sleep(d)
                finally:
                    relay(False)
                on_s = time.monotonic() - t0
                # Asked before the volume, so the answer rests on the pump and not on the number.
                ran = ask_yn("  Did the pump run for the whole time? (Y/N): ")
                time.sleep(DRAIN_S)
                g = ask_ml()
                rerun = "N"
                if ran == "N":
                    rerun = ask_yn("  Run Trial %d, %d s again? (Y/N): " % (trial, d))
                w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), d, trial, "%.3f" % on_s, g, ran, rerun])
                f.flush()
                rows.append((d, g, ran))
                if rerun == "N":
                    done += 1
        except KeyboardInterrupt:
            f.write("# INTERRUPTED: run not complete\n")
            sys.exit("\nInterrupted. To continue: python3 pump_bench.py resume " + name)
        finally:
            relay(False)
    failed = sum(1 for r in rows if r[2] == "N")
    print("pump did not run fully: %d of %d attempts (kept in the log)" % (failed, len(rows)))
    ok = [(x, y) for x, y, ran in rows if ran == "Y"]
    for d in DURATIONS_S:
        g = [y for x, y in ok if x == d]
        if len(g) < 2:
            print("%2d s: only %d full runs, no statistics" % (d, len(g)))
            continue
        print("%2d s: n %d, mean %.1f mL, sd %.1f, min %.1f, max %.1f" % (d, len(g), statistics.mean(g), statistics.stdev(g), min(g), max(g)))
    if len({x for x, _ in ok}) > 1:
        fit = statistics.linear_regression([x for x, _ in ok], [y for _, y in ok])
        print("fit (full runs only): mL = %.2f * seconds + %.2f" % (fit.slope, fit.intercept))
    print("log:", name)


if __name__ == "__main__":
    main()
