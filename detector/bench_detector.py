#!/usr/bin/env python3
"""Time the container detector on the machine it runs on (run it on the Raspberry Pi, or on any PC for comparison).

    python3 bench_detector.py --models models/*.lite --images images --labels labels.txt --runs 200

For every model it times, per frame: `prep` (resize 640x480 -> 320x320, BGR -> RGB, scaling or quantisation), `invoke`
(set_tensor + Interpreter.invoke) and `decode` (read the output tensors, take the highest score), and `total`. It then runs
the 22 test images once and counts how many are classified correctly, as a check that the model runs on sensible input. That
count comes from this script's own preprocessing and the model's built-in post-processing; it is not the Edge Impulse test
figure (Edge Impulse's own pipeline reports 21 of 22 for the float32 model). The JSON file records the machine, so a PC run
and a Pi run can never be mixed up.

The preprocessing and decoding follow agent/perception.py (ContainerDetector): same resize, same colour order, the highest-
scoring box with a score of at least 0.5. Two things differ because the models come from Edge Impulse: the input is scaled to
0..1 (float32) or quantised with the model's own scale and zero point (int8), and the four output tensors are found by their
shape. A frame is a decoded 640x480 image from memory, so the camera and the disk are not part of the time.
"""
import argparse, datetime, glob, importlib, json, os, platform, shutil, socket, subprocess, sys, time
import numpy as np
import cv2

CLASS_FROM_PREFIX = {"c200": "200 ml", "c500": "500 ml", "c600": "600 ml", "notable": "not able to supply water"}


def load_interpreter(path, threads):
    kw = {"model_path": path}
    if threads:
        kw["num_threads"] = threads
    for mod in ("tflite_runtime.interpreter", "ai_edge_litert.interpreter"):
        try:
            m = importlib.import_module(mod)
            top = importlib.import_module(mod.split(".")[0])
            return m.Interpreter(**kw), f"{mod.split('.')[0]} {getattr(top, '__version__', '?')}"
        except ImportError:
            pass
    import tensorflow as tf
    return tf.lite.Interpreter(**kw), f"tensorflow {tf.__version__}"


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return None


def read(path):
    try:
        return open(path).read().strip()
    except Exception:
        return None


def machine_info():
    info = {"host": socket.gethostname(), "platform": platform.platform(), "machine": platform.machine(),
            "python": sys.version.split()[0], "numpy": np.__version__, "opencv": cv2.__version__,
            "logical_cpus": os.cpu_count(), "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "device_tree_model": (read("/proc/device-tree/model") or "").strip("\x00") or None,
            "cpu_governor": read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
            "cpu_khz_now": read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"),
            "cpu_khz_max": read("/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq")}
    cpu = read("/proc/cpuinfo")
    if cpu:
        for line in cpu.splitlines():
            if line.lower().startswith(("model name", "hardware", "model\t")):
                info.setdefault("cpuinfo", []).append(line.strip())
        info["cpuinfo"] = sorted(set(info.get("cpuinfo", [])))[:4]
    if shutil.which("vcgencmd"):
        info["vcgencmd_temp_start"] = run(["vcgencmd", "measure_temp"])
        info["vcgencmd_throttled_start"] = run(["vcgencmd", "get_throttled"])
    return info


def stats(ns):
    a = np.asarray(ns, dtype=np.float64) / 1e6
    return {"n": int(a.size), "mean_ms": float(a.mean()), "std_ms": float(a.std(ddof=1)) if a.size > 1 else 0.0,
            "min_ms": float(a.min()), "p50_ms": float(np.percentile(a, 50)), "p95_ms": float(np.percentile(a, 95)),
            "p99_ms": float(np.percentile(a, 99)), "max_ms": float(a.max())}


class Detector:
    def __init__(self, path, labels, threads):
        self.interp, self.runtime = load_interpreter(path, threads)
        self.interp.allocate_tensors()
        self.inp = self.interp.get_input_details()[0]
        self.outs = self.interp.get_output_details()
        self.labels = labels
        self.h, self.w = int(self.inp["shape"][1]), int(self.inp["shape"][2])
        self.dtype = self.inp["dtype"]
        self.scale, self.zero = self.inp["quantization"]
        self.map = None

    def prep(self, frame_bgr):
        x = cv2.cvtColor(cv2.resize(frame_bgr, (self.w, self.h)), cv2.COLOR_BGR2RGB)[None]
        if self.dtype == np.float32:
            return x.astype(np.float32) * (1.0 / 255.0)
        q = np.round(x.astype(np.float32) / 255.0 / self.scale + self.zero)
        return np.clip(q, np.iinfo(self.dtype).min, np.iinfo(self.dtype).max).astype(self.dtype)

    def find_outputs(self):
        vals = [(o, self.interp.get_tensor(o["index"])) for o in self.outs]
        d = {}
        two = []
        for o, a in vals:
            if a.ndim == 3 and a.shape[-1] == 4:
                d["boxes"] = o["index"]
            elif a.size == 1:
                d["count"] = o["index"]
            else:
                two.append((o, a))
        frac = [float(np.abs(a - np.round(a)).sum()) for _, a in two]
        s = int(np.argmax(frac)) if frac[0] != frac[1] else 0     # scores have fractions, class ids are whole numbers
        d["scores"], d["classes"] = two[s][0]["index"], two[1 - s][0]["index"]
        self.map = d

    def decode(self, thr=0.5):
        g = self.interp.get_tensor
        scores = np.asarray(g(self.map["scores"]))[0]
        k = int(np.argmax(scores))
        if scores[k] < thr:
            return None
        cls = int(np.asarray(g(self.map["classes"]))[0][k])
        box = np.clip(np.asarray(g(self.map["boxes"]))[0][k], 0.0, 1.0)
        return (self.labels[cls] if 0 <= cls < len(self.labels) else str(cls)), float(scores[k]), box

    def detect(self, frame):
        self.interp.set_tensor(self.inp["index"], self.prep(frame))
        self.interp.invoke()
        if self.map is None:
            self.find_outputs()
        return self.decode()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--runs", type=int, default=200, help="timed frames per model (default 200)")
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument("--threads", type=int, default=None, help="interpreter threads (default: the runtime's default)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    labels = [s.strip() for s in open(a.labels) if s.strip()]
    files = sorted(sum((glob.glob(os.path.join(a.images, e)) for e in ("*.jpg", "*.jpeg", "*.png")), []))
    if not files:
        sys.exit(f"no images in {a.images}")
    frames = [cv2.imread(f) for f in files]
    frames = [cv2.resize(f, (640, 480)) if f.shape[:2] != (480, 640) else f for f in frames]
    result = {"machine": machine_info(), "threads_requested": a.threads, "frames_in_folder": len(files),
              "runs": a.runs, "warmup": a.warmup, "models": {}}
    print(f"{result['machine']['host']}  {result['machine']['machine']}  {result['machine'].get('device_tree_model') or result['machine']['platform']}")

    for path in a.models:
        det = Detector(path, labels, a.threads)
        for i in range(a.warmup):
            det.detect(frames[i % len(frames)])
        prep, inv, dec, tot = [], [], [], []
        pc = time.perf_counter_ns
        for i in range(a.runs):
            f = frames[i % len(frames)]
            t0 = pc(); x = det.prep(f)
            t1 = pc(); det.interp.set_tensor(det.inp["index"], x); det.interp.invoke()
            t2 = pc(); det.decode()
            t3 = pc()
            prep.append(t1 - t0); inv.append(t2 - t1); dec.append(t3 - t2); tot.append(t3 - t0)
        entry = {"file": os.path.basename(path), "bytes": os.path.getsize(path), "runtime": det.runtime,
                 "input": f"{det.dtype.__name__} {list(det.inp['shape'])}", "input_quantization": [float(det.scale), int(det.zero)],
                 "stages": {"prep": stats(prep), "invoke": stats(inv), "decode": stats(dec), "total": stats(tot)}}
        ok = n = 0
        rows = []
        for f, img in zip(files, frames):
            truth = CLASS_FROM_PREFIX.get(os.path.basename(f).split("_")[0])
            r = det.detect(img)
            pred = r[0] if r else "no detection"
            if truth:
                n += 1; ok += pred == truth
            rows.append([os.path.basename(f), truth, pred, None if not r else round(r[1], 3)])
        entry["top1_on_images"] = {"correct": ok, "of": n, "rows": rows}
        result["models"][os.path.basename(path)] = entry
        s = entry["stages"]["total"]
        print(f"\n{entry['file']}  [{det.runtime}, {entry['input']}]")
        for k in ("prep", "invoke", "decode", "total"):
            v = entry["stages"][k]
            print(f"  {k:7s} mean {v['mean_ms']:9.2f} ms  sd {v['std_ms']:7.2f}  p50 {v['p50_ms']:9.2f}  p95 {v['p95_ms']:9.2f}  p99 {v['p99_ms']:9.2f}  max {v['max_ms']:9.2f}")
        print(f"  top-1 on the {n} test images: {ok} correct")

    if shutil.which("vcgencmd"):
        result["machine"]["vcgencmd_temp_end"] = run(["vcgencmd", "measure_temp"])
        result["machine"]["vcgencmd_throttled_end"] = run(["vcgencmd", "get_throttled"])
    out = a.out or f"detector_bench_{result['machine']['host']}_{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}.json"
    json.dump(result, open(out, "w"), indent=1)
    print("\nwritten:", out)


if __name__ == "__main__":
    main()
