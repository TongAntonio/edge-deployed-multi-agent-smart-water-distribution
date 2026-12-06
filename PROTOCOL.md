# Protocol lock sheet

Fill in every field and commit this file **before the first run on the Pi**. Do not change a locked field afterwards; add a dated note below the table instead.

Status: **NOT LOCKED** (change to `LOCKED <date and time, Bangkok>` when done)

## 1. What will be reported

- Per-stage software timing (mean and p99, milliseconds) for `memory_stub`, `mqtt_default`, `mqtt_nodelay_clients`
- Test-suite result at the locked commit
- Detector inference time per image (`prep`, `invoke`, `decode`, `total`) for the float32 and int8 models, default threads and 4 threads
- Optional: `tflite` (inference inside the agent) and `real_sensors` cases, if the hardware is connected

Not reported from these runs: dispensing success, fairness, user behaviour, satisfaction, detector accuracy.

## 2. Fixed parameters

| Item | Value |
|---|---|
| Runs per case | 5 |
| Steps per run | 2000 |
| Detector runs per model | 200 |
| MQTT broker | Mosquitto on the same Pi, `localhost:1883` |
| Command | `python3 pi-tests/run_pi_tests.py --repo water --out ~/pi_results` plus any optional flags listed here: |

## 3. Locked identifiers

| Item | Value |
|---|---|
| Code repository commit (`git -C water rev-parse HEAD`) | _fill in_ (`main` was `75b6c1c5b1c7b5f66f187ebb00efc62fb47a3b75` on 2026-12-06; confirm it is still the commit you want) |
| This repository commit (`git -C pi-tests rev-parse HEAD`) | _fill in_ |
| `run_pi_tests.py` SHA-256 | `11008a83c68ac810b11c81209c492d1dfcbcfb2f05f1fde932689fa3e41e8652` |
| `bench_detector.py` SHA-256 | `6e12a95452469857698a1df3098f5fc6b617b2f4cdd032a0267aaa9d7b7ccb08` |
| float32 model file name and SHA-256 | _fill in_ |
| int8 model file name and SHA-256 | _fill in_ |
| Image set used by `bench_detector.py` (timing only) | _fill in: folder name, number of images_ |

## 4. Hardware record

| Item | Value |
|---|---|
| Raspberry Pi model and RAM | _fill in_ |
| OS and version | _fill in_ |
| Power supply | _fill in_ |
| Cooling | _fill in_ |
| Camera, sensors, pump connected during the runs | _fill in_ |
| Date and time of locking (Bangkok) | _fill in_ |

## 5. Stop and repeat rules

- Every run is kept, including failed ones.
- A run is repeated only for a stated external cause (for example `get_throttled` not `0x0`, power loss); both result sets are kept and both are reported.
- No run is repeated because the numbers look worse than expected.

## 6. After the runs

| Item | Value |
|---|---|
| Archive name | _fill in_ |
| Archive SHA-256 (printed by the runner) | _fill in_ |
| Failed runs | _fill in_ |
| Deviations from this protocol | _fill in, or "none"_ |
