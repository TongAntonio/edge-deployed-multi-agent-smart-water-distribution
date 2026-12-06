#!/usr/bin/env python3
"""Run the repository's timing benchmark on a Raspberry Pi and keep every raw output.

Keep this file OUTSIDE the repository, then run (inside the virtual environment):

    python3 run_pi_tests.py --repo ~/Multi-Agent-Smart-Water-Distribution-with-Computer-Vision-Based

It measures software timing, and optionally detector inference. It does NOT measure dispensing
success, fairness, users or satisfaction. Failed runs are recorded, not removed.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import tarfile


def sh(cmd, cwd=None, timeout=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # recorded in the log, never hidden
        return -1, "", f"{type(e).__name__}: {e}"


def one(cmd, cwd=None):
    rc, out, _ = sh(cmd, cwd=cwd, timeout=30)
    return out.strip() if rc == 0 else None


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().rstrip(b"\0").decode(errors="replace")
    except OSError:
        return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pi_state():
    if not shutil.which("vcgencmd"):
        return None
    return {"temp": one(["vcgencmd", "measure_temp"]), "throttled": one(["vcgencmd", "get_throttled"])}


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def mean_sd(values):
    if not values:
        return "-"
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return f"{statistics.mean(values):.3f} +/- {sd:.3f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default="~/pi_results")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--mqtt-host", default="localhost")
    ap.add_argument("--skip-mqtt", action="store_true")
    ap.add_argument("--model", help="TFLite model: adds a case with real inference")
    ap.add_argument("--labels")
    ap.add_argument("--images", help="folder of frames for the TFLite case")
    ap.add_argument("--hardware-config", help="config/agent.yaml: adds a case with real sensor reads (pump never runs)")
    ap.add_argument("--detector-pkg", help="folder holding bench_detector.py, models/, images/, labels.txt")
    ap.add_argument("--allow-non-pi", action="store_true", help="dry run on another computer; folder is marked NOT-A-PI")
    args = ap.parse_args()

    def full(p):
        return os.path.abspath(os.path.expanduser(p)) if p else None

    repo = full(args.repo)
    if not os.path.isfile(os.path.join(repo, "tools", "bench_stages.py")):
        sys.exit(f"tools/bench_stages.py not found in {repo}")
    for p in (args.model, args.labels, args.images, args.hardware_config, args.detector_pkg):
        if p and not os.path.exists(full(p)):
            sys.exit(f"path not found: {full(p)}")
    board = read_text("/proc/device-tree/model")
    is_pi = bool(board and "Raspberry Pi" in board)
    if not is_pi and not args.allow_non_pi:
        sys.exit("This is not a Raspberry Pi. Results from another computer must not be reported as Pi results.")
    commit = one(["git", "rev-parse", "HEAD"], cwd=repo)
    changes = one(["git", "status", "--porcelain"], cwd=repo)
    if commit is None or changes is None:
        sys.exit("The repository must be a git clone, so the exact code version can be recorded.")
    if changes:
        sys.exit("The repository has uncommitted changes. Commit them or use a fresh clone:\n" + changes)

    if not args.skip_mqtt:
        try:
            socket.create_connection((args.mqtt_host, 1883), timeout=3).close()
        except OSError as e:
            sys.exit(f"MQTT broker {args.mqtt_host}:1883 is not reachable ({e}). Start Mosquitto or use --skip-mqtt.")

    now = datetime.datetime.now(datetime.timezone.utc)
    name = ("pi_" if is_pi else "NOT-A-PI_") + now.strftime("%Y%m%dT%H%M%SZ")
    outdir = os.path.join(full(args.out), name)
    os.makedirs(outdir, exist_ok=False)  # never overwrite earlier results

    inputs = {}
    for key, path in (("runner", os.path.abspath(__file__)), ("model", full(args.model)), ("labels", full(args.labels)),
                      ("hardware_config", full(args.hardware_config)),
                      ("policy", os.path.join(repo, "models", "policy.npz"))):
        if path:
            inputs[key] = {"path": path, "sha256": sha256(path) if os.path.isfile(path) else None}
    for key, folder in (("images", full(args.images)),):
        if folder:
            files = sorted(f for f in glob.glob(os.path.join(folder, "*")) if os.path.isfile(f))
            inputs[key] = {os.path.basename(f): sha256(f) for f in files}

    manifest = {
        "started_utc": now.isoformat(timespec="seconds"),
        "started_local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "is_raspberry_pi": is_pi, "board": board, "platform": platform.platform(),
        "os_release": read_text("/etc/os-release"), "python": platform.python_version(),
        "cpu_governor": read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
        "git_commit": commit, "mosquitto_conf": read_text("/etc/mosquitto/mosquitto.conf"),
        "mosquitto_conf_d": {os.path.basename(f): read_text(f) for f in glob.glob("/etc/mosquitto/conf.d/*.conf")},
        "command_line": sys.argv, "inputs": inputs, "runs": [],
    }
    write(os.path.join(outdir, "pip_freeze.txt"), sh([sys.executable, "-m", "pip", "freeze"])[1])

    print("running the test suite ...")
    rc, out, err = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--continue-on-collection-errors"], cwd=repo, timeout=3600)
    write(os.path.join(outdir, "pytest.log"), out + "\n--- stderr ---\n" + err)
    manifest["pytest_returncode"] = rc
    manifest["pytest_result"] = (out.strip().splitlines() or ["no output"])[-1]

    mqtt = ["--link", "mqtt", "--mqtt-host", args.mqtt_host]
    cases = [("memory_stub", [])]
    if not args.skip_mqtt:
        cases += [("mqtt_default", mqtt), ("mqtt_nodelay_clients", mqtt + ["--tcp-nodelay"])]
    if args.model:
        extra = ["--detector", "tflite", "--model", full(args.model)]
        if args.labels:
            extra += ["--labels", full(args.labels)]
        if args.images:
            extra += ["--images", full(args.images)]
        cases.append(("tflite", extra))
    if args.hardware_config:
        cases.append(("real_sensors", ["--hardware", "real", "--config", full(args.hardware_config)]))

    for case, extra in cases:
        for i in range(1, args.runs + 1):
            stem = os.path.join(outdir, f"{case}_run{i}")
            cmd = [sys.executable, "-m", "tools.bench_stages", "--steps", str(args.steps),
                   "--out", stem + ".json", "--raw", stem + "_raw.csv"] + extra
            print(f"{case} run {i}/{args.runs} ...", flush=True)
            before = pi_state()
            rc, out, err = sh(cmd, cwd=repo, timeout=3600)
            write(stem + ".log", out + "\n--- stderr ---\n" + err)
            manifest["runs"].append({"case": case, "run": i, "command": cmd, "returncode": rc,
                                     "state_before": before, "state_after": pi_state()})
            if rc != 0:
                print(f"  FAILED (return code {rc}), see {stem}.log")

    if args.detector_pkg:
        pkg = full(args.detector_pkg)
        models = sorted(glob.glob(os.path.join(pkg, "models", "*.lite")))
        manifest["detector_pkg_files"] = {os.path.relpath(f, pkg): sha256(f)
                                          for f in sorted(glob.glob(os.path.join(pkg, "**", "*"), recursive=True))
                                          if os.path.isfile(f)}
        for case, extra in (("detector_default", []), ("detector_threads4", ["--threads", "4"])):
            cmd = [sys.executable, "bench_detector.py", "--models"] + models + [
                "--images", "images", "--labels", "labels.txt", "--runs", "200",
                "--out", os.path.join(outdir, case + ".json")] + extra
            print(f"{case} ...", flush=True)
            before = pi_state()
            rc, out, err = sh(cmd, cwd=pkg, timeout=3600) if models else (-1, "", "no models/*.lite found")
            write(os.path.join(outdir, case + ".log"), out + "\n--- stderr ---\n" + err)
            manifest["runs"].append({"case": case, "run": 1, "command": cmd, "returncode": rc,
                                     "state_before": before, "state_after": pi_state()})
            if rc != 0:
                print(f"  FAILED (return code {rc}), see {case}.log")

    lines = [f"# Timing results: {name}", "", f"Board: {board or 'not a Raspberry Pi'}", f"Commit: {commit}",
             f"Test suite: {manifest['pytest_result']} (return code {manifest['pytest_returncode']})", "",
             "Software timing only. Stub detector and simulated sensors unless the case name says otherwise.",
             "Mean +/- SD across the successful runs, in milliseconds.", ""]
    for case, _ in cases:
        results = []
        for r in manifest["runs"]:
            path = os.path.join(outdir, f"{case}_run{r['run']}.json")
            if r["case"] == case and r["returncode"] == 0 and os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    results.append(json.load(f))
        lines += [f"## {case}: {len(results)} of {args.runs} runs succeeded", ""]
        if not results:
            continue
        lines += ["Components: " + "; ".join(f"{k}={v}" for k, v in results[0]["components"].items()), "",
                  "| Stage | mean | p99 |", "|---|---|---|"]
        for stage in sorted({s for res in results for s in res["stages"]}):
            got = [res["stages"][stage] for res in results if stage in res["stages"]]
            lines.append(f"| {stage} | {mean_sd([g['mean_ms'] for g in got])} | {mean_sd([g['p99_ms'] for g in got])} |")
        rts = [res["link_roundtrip"] for res in results if res.get("link_roundtrip")]
        if rts:
            lines += ["", f"Link round trip: mean {mean_sd([t['mean_ms'] for t in rts])}; "
                          f"lost {sum(t['n_lost'] for t in rts)} of {sum(t['n_sent'] for t in rts)}"]
        late = sum(res.get("steps_without_ack_in_time") or 0 for res in results)
        lines += ["", f"Steps without ACK in time: {late}", ""]
    failed = [f"{r['case']} run {r['run']}" for r in manifest["runs"] if r["returncode"] != 0]
    lines += ["## Failed runs", "", ", ".join(failed) if failed else "none", ""]
    write(os.path.join(outdir, "summary.md"), "\n".join(lines))

    manifest["finished_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    write(os.path.join(outdir, "manifest.json"), json.dumps(manifest, indent=2))
    sums = [f"{sha256(f)}  {os.path.basename(f)}" for f in sorted(glob.glob(os.path.join(outdir, "*")))]
    write(os.path.join(outdir, "SHA256SUMS"), "\n".join(sums) + "\n")
    archive = outdir + ".tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(outdir, arcname=name)
    print(f"\nresults folder: {outdir}\narchive:        {archive}\narchive sha256: {sha256(archive)}")
    if failed:
        print("failed runs:", ", ".join(failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
