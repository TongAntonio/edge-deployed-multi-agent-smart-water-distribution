#!/usr/bin/env python3
"""DHT22 bench test: Raspberry Pi 5, kernel dht11 driver (also decodes DHT22).

Wiring (header pins): VCC=1 (3.3V), DATA=7 (GPIO4), GND=9.
Load the driver first:  sudo dtoverlay dht11 gpiopin=4

Usage:
  python3 dht22_bench.py check   # 3 reads, smoke test only
  python3 dht22_bench.py run     # 100 reads, 3 s apart
"""
import datetime
import errno
import glob
import hashlib
import os
import statistics
import sys
import time

N_READS = 100
GAP_S = 3.0
LABEL = "DHT22, kernel dht11 driver, Raspberry Pi 5, bench test, real sensor, no cabinet"
IIO_GLOB = "/sys/bus/iio/devices/iio:device*"


def find_device():
    for d in sorted(glob.glob(IIO_GLOB)):
        if (os.path.exists(os.path.join(d, "in_temp_input"))
                and os.path.exists(os.path.join(d, "in_humidityrelative_input"))):
            return d
    return None


def read_value(path):
    with open(path) as f:
        return int(f.read().strip())


def read_once(dev):
    """One attempt. Returns (temp_milli_C, hum_milli_pct, status)."""
    values = []
    for tag, name in (("temp", "in_temp_input"), ("hum", "in_humidityrelative_input")):
        try:
            values.append(read_value(os.path.join(dev, name)))
        except OSError as e:
            return None, None, tag + "_" + errno.errorcode.get(e.errno, "OSError%s" % e.errno)
        except ValueError:
            return None, None, tag + "_bad_value"
    return values[0], values[1], "ok"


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
    n = 3 if mode == "check" else N_READS
    dev = find_device()
    if dev is None:
        print("No sensor device found. Load the driver first:")
        print("  sudo dtoverlay dht11 gpiopin=4")
        sys.exit(1)
    room = "not asked (check mode)"
    if mode == "run":
        room = input("Room conditions (e.g. AC off, window open): ").strip() or "not given"

    outdir = os.path.expanduser("~/bench_results")
    os.makedirs(outdir, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(outdir, "dht22_%s_%s.csv" % (mode, stamp))
    sha = script_hash()

    ok_t, ok_h, fails = [], [], {}
    done, interrupted = 0, False
    with open(path, "w") as f:
        f.write("# %s\n" % LABEL)
        f.write("# mode=%s n=%d gap_s=%s\n" % (mode, n, GAP_S))
        f.write("# board=%s kernel=%s\n" % (board_model(), os.uname().release))
        f.write("# room=%s\n" % room)
        f.write("# script_sha256=%s\n" % sha)
        if mode == "check":
            f.write("# SMOKE TEST ONLY, not data\n")
        f.write("time_iso,trial,status,temp_milli_c,hum_milli_pct\n")
        start = time.monotonic()
        try:
            for i in range(n):
                wait = start + i * GAP_S - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                t, h, status = read_once(dev)
                now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
                f.write("%s,%d,%s,%s,%s\n" % (now, i + 1, status,
                        "" if t is None else t, "" if h is None else h))
                f.flush()
                done += 1
                if status == "ok":
                    ok_t.append(t)
                    ok_h.append(h)
                    print("%3d/%d ok    %.1f C  %.1f %%" % (i + 1, n, t / 1000.0, h / 1000.0))
                else:
                    fails[status] = fails.get(status, 0) + 1
                    print("%3d/%d FAIL  %s" % (i + 1, n, status))
        except KeyboardInterrupt:
            interrupted = True
        lines = ["mode %s | attempts %d/%d | ok %d/%d" % (mode, done, n, len(ok_t), n)]
        if interrupted:
            lines.append("INTERRUPTED: run incomplete, not data (keep this log)")
        if fails:
            lines.append("failures: " + ", ".join("%s x%d" % kv for kv in sorted(fails.items())))
        if ok_t:
            lines.append("temp C   : min %.1f  max %.1f  mean %.2f" % (
                min(ok_t) / 1000.0, max(ok_t) / 1000.0, statistics.mean(ok_t) / 1000.0))
            lines.append("humidity : min %.1f  max %.1f  mean %.2f %%" % (
                min(ok_h) / 1000.0, max(ok_h) / 1000.0, statistics.mean(ok_h) / 1000.0))
        lines.append("No accuracy claim: no reference thermometer or hygrometer.")
        for ln in lines:
            f.write("# SUMMARY %s\n" % ln)
    print("\n".join(lines))
    print("Log saved: %s\nScript sha256: %s" % (path, sha))


if __name__ == "__main__":
    main()
