# Edge-Deployed Multi-Agent Smart Water Distribution: Raspberry Pi test runner and raw results

Companion repository for the paper *Edge-Deployed Multi-Agent Smart Water Distribution with Computer Vision-Based Container Detection and AI-Driven Behavior Forecasting for Disaster Relief in Smart Cities* (Wuttachai Chumyen).

## Status

One Raspberry Pi run set exists: `results/pi_20261212T140448Z.tar.gz` (Raspberry Pi 5 Model B, 12 December 2026, 21:04 to 21:08 Bangkok). It is a software-timing run only: stub detector, simulated sensors and pump, Mosquitto on the same Pi. Details and caveats are in `results/README.md`. No other Raspberry Pi results exist, and nothing else in this repository is a hardware measurement. Anything named `NOT-A-PI_*` is a dry run on another computer and is never reported as a Pi result.

## What this repository holds

| Path | What it is |
|---|---|
| `run_pi_tests.py` | Runs the test suite and the timing benchmark of the code repository on a Raspberry Pi and keeps every raw output (including failed runs) |
| `detector/bench_detector.py` | Measures per-image inference time of the two container-detector models (float32, int8) |
| `detector/labels.txt` | The four class names used by the detector |
| `PROTOCOL.md` | Lock sheet: filled in and committed **before** the first run |
| `results/` | Raw results archives from real runs, each with its SHA-256 |

The code under test is **not** copied here. It lives in
[Multi-Agent-Smart-Water-Distribution-with-Computer-Vision-Based](https://github.com/TongAntonio/Multi-Agent-Smart-Water-Distribution-with-Computer-Vision-Based) and is pinned to one commit in `PROTOCOL.md`.

Model files (`*.lite`) and test images are not stored in git (about 15 MB of models). Copy them to the Pi separately; their SHA-256 values go into `PROTOCOL.md`.

## What can and cannot be measured

Measured by these scripts, on the Pi:
- time of each software stage of the agent (decide, step, forecast, link round trip)
- MQTT round trips on a single machine (broker on the same Pi)
- model inference time per image, if the detector package is supplied
- sensor read time, if `--hardware-config` is supplied (the pump never runs)

Not measured by these scripts: dispensing success rate, fairness, behaviour of real users, satisfaction, multi-dispenser operation, or detector accuracy. The "top-1 correct" count printed by `bench_detector.py` only shows that the model runs on real images; it is not an accuracy figure. An accuracy claim needs a new image set photographed after `PROTOCOL.md` is locked, with cups that are not in the training set.

## Run on the Pi (Raspberry Pi OS Bullseye or newer)

Keep the runner **outside** the code repository: the runner refuses to start if the repository has uncommitted changes, and it records the exact commit.

```bash
sudo apt update && sudo apt install -y git python3-venv mosquitto

# this repository (runner) and the code under test, in two separate folders
git clone https://github.com/TongAntonio/edge-deployed-multi-agent-smart-water-distribution pi-tests
git clone https://github.com/TongAntonio/Multi-Agent-Smart-Water-Distribution-with-Computer-Vision-Based.git water
git -C water checkout <COMMIT FROM PROTOCOL.md>

python3 -m venv venv && . venv/bin/activate
pip install numpy pyyaml "paho-mqtt>=1.6" opencv-python-headless gymnasium pytest

# software timing: test suite + memory/MQTT cases, 5 runs each
python3 pi-tests/run_pi_tests.py --repo water --out ~/pi_results
```

Optional cases (add to the command above):
- `--model X.lite --labels water/models/labels.txt --images DIR`: inference time inside the agent (install `ai-edge-litert` first; keep the model outside the code repository)
- `--detector-pkg DIR`: runs `bench_detector.py` on a folder holding `bench_detector.py`, `models/`, `images/`, `labels.txt` (copy `detector/` and add the models and images)
- `--hardware-config water/config/agent.yaml`: reads the real sensors; the pump never runs

Use the original power adapter, close other programs, and leave the CPU governor and clock settings alone. The runner records board model, OS, Python, governor, `vcgencmd` temperature and throttling state before and after each run. If `get_throttled` is not `0x0`, the Pi was limited during the run: fix the cause and run again, and keep both result sets.

The run writes `~/pi_results/pi_<timestamp>/` and a `.tar.gz` of it, and prints the archive's SHA-256. Put the archive under `results/` and record the SHA-256 in `PROTOCOL.md`.

If the board is not a Raspberry Pi the runner stops. `--allow-non-pi` is for dry runs only and marks the output folder `NOT-A-PI_`.

## Reporting rules

1. Every number in the paper is traceable to a file in `results/` or says that it is a simulation or not measured.
2. Pi-measured, simulated and not-measured results are labelled as such, in separate places.
3. No run is deleted or repeated to obtain a better number. Failed runs stay in the archive.
4. Results are reported as measured, including when they are worse than a baseline.

## Files and checksums

| File | SHA-256 |
|---|---|
| `run_pi_tests.py` | `11008a83c68ac810b11c81209c492d1dfcbcfb2f05f1fde932689fa3e41e8652` |
| `detector/bench_detector.py` | `6e12a95452469857698a1df3098f5fc6b617b2f4cdd032a0267aaa9d7b7ccb08` |

## AI assistance

`run_pi_tests.py` and `detector/bench_detector.py` were written with Claude (Anthropic) at the author's request. The author runs them on the hardware and is responsible for the results reported.
