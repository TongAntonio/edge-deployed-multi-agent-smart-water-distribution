# Protocol lock sheet

Fill in every field and commit this file **before the first run on the Pi**. Do not change a locked field afterwards; add a dated note below the table instead.

Status: **LOCKED 2026-12-12 21:01 Bangkok**

Label for anything reported from these runs: *software timing, Raspberry Pi 5 (1 GB), stub detector, simulated sensors and pump, loopback broker*.

## 1. What will be reported

- Per-stage software timing (mean and p99, milliseconds) for `memory_stub`, `mqtt_default`, `mqtt_nodelay_clients`
- Test-suite result at the locked commit

Not run in this session (no flag is passed for them, see section 2): detector inference time (`bench_detector.py`, float32 and int8 models), the `tflite` case and the `real_sensors` case. This run uses the stub detector, simulated sensors and a simulated pump. No camera, sensor, relay or pump is connected.

Not reported from these runs: dispensing success, fairness, user behaviour, satisfaction, detector accuracy.

## 2. Fixed parameters

| Item | Value |
|---|---|
| Runs per case | 5 (runner default) |
| Steps per run | 2000 (runner default) |
| Detector runs per model | not run in this session |
| MQTT broker | Mosquitto 2.0.21 (Debian package) on the same Pi, `localhost:1883`, default configuration, loopback only |
| Command | `python3 pi-tests/run_pi_tests.py --repo water --out ~/pi_results` plus any optional flags listed here: **none** (no `--model`, `--labels`, `--images`, `--hardware-config`, `--detector-pkg`, `--skip-mqtt`, `--allow-non-pi`) |

## 3. Locked identifiers

| Item | Value |
|---|---|
| Code repository commit (`git -C water rev-parse HEAD`) | `edd533e4266aa504d825452a07e1d6412defbd9e` (checked on the Pi on 2026-12-12 after `git clone`; `git status --short` empty) |
| This repository commit (`git -C pi-tests rev-parse HEAD`) | The commit that contains this filled sheet, the one after `5f681b2f0a88d5553acddb8bd7741a0cd422fc37`. A commit cannot contain its own hash, so it is recorded in the dated note at the end after the Pi has cloned it. |
| `run_pi_tests.py` SHA-256 | `11008a83c68ac810b11c81209c492d1dfcbcfb2f05f1fde932689fa3e41e8652` (same value checked on the Pi copy on 2026-12-12) |
| `bench_detector.py` SHA-256 | `6e12a95452469857698a1df3098f5fc6b617b2f4cdd032a0267aaa9d7b7ccb08` (not used in this session) |
| float32 model file name and SHA-256 | not used in this session |
| int8 model file name and SHA-256 | not used in this session |
| Image set used by `bench_detector.py` (timing only) | not used in this session |

## 4. Hardware record

| Item | Value |
|---|---|
| Raspberry Pi model and RAM | Raspberry Pi 5 Model B Rev 1.1, 1 GB (990 MiB visible to Linux, swap 989 MiB) |
| OS and version | Raspberry Pi OS (64-bit), Debian 13 (trixie) 13.8, kernel 6.18.65+rpt-rpi-2712 aarch64; console boot (no desktop session); Python 3.13 in a virtual environment `~/venv` outside both repositories (numpy 2.5.5, pyyaml 6.0.4, paho-mqtt 2.2.0, opencv-python-headless 5.1.0.95, gymnasium 1.4.0, pytest 9.2.0; the runner records the full `pip freeze`) |
| Power supply | 95 W USB-C PD charger with a USB-C to USB-C cable, not the official 27 W Raspberry Pi supply. `vcgencmd get_throttled` was `0x0` and the temperature 49.9 °C at idle on 2026-12-12; the runner records `get_throttled` for every round. |
| Cooling | None: no heatsink and no fan (confirmed by the owner) |
| Camera, sensors, pump connected during the runs | None connected |
| Network | Wi-Fi through an iPhone personal hotspot (hostname `Wuttachai`); the tests use the loopback broker only |
| Date and time of locking (Bangkok) | 2026-12-12 21:01 |

## 5. Stop and repeat rules

- Every run is kept, including failed ones.
- A run is repeated only for a stated external cause (for example `get_throttled` not `0x0`, power loss); both result sets are kept and both are reported.
- No run is repeated because the numbers look worse than expected.

## 6. After the runs

| Item | Value |
|---|---|
| Archive name | `results/pi_20261212T140448Z.tar.gz` |
| Archive SHA-256 (printed by the runner) | `acb8d716640db3650c42164f35b18b3a9d500c5f64c5852f2654300ff7b655bf` (the file in this repository gives the same value) |
| Failed runs | none: 15 of 15 rounds returned code 0, `get_throttled` was `0x0` before and after every round, no run was repeated or excluded |
| Deviations from this protocol | none |

## 7. Dated notes

- 2026-12-12 (before locking): the template listed detector inference timing among the reported items. It was moved to "not run in this session" because no model files or image set are used and the stub detector is used instead. Sections 2 and 3 were filled to match. Nothing was run on the Pi before this commit.
- 2026-12-12 (after the run): on the Pi, `git -C pi-tests rev-parse HEAD` gave `48afc9fdd0d1764a58f0024f98ffae378a59feee`, the commit that contains the filled sheet (pushed 21:01 Bangkok, before the run). The run started 21:04:48 and finished 21:08:12 Bangkok. CPU governor `ondemand`. Temperature 48.8 to 52.1 °C. The test suite gave 82 passed, 3 skipped; the log does not record the skip reasons. The archive is published unmodified and its paths contain the Linux user name of the Pi. The link round trip through the local MQTT broker was about 88 ms (default clients) and about 44 ms (TCP_NODELAY on the clients); the cause was not investigated in this run.
