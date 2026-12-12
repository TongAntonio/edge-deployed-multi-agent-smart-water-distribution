# Results

Raw archives from real Raspberry Pi runs go here, one `pi_<timestamp>.tar.gz` per run set, with its SHA-256 recorded in `../PROTOCOL.md`. Do not add `NOT-A-PI_*` folders here.

| Archive | SHA-256 | What it is |
|---|---|---|
| `pi_20261212T140448Z.tar.gz` | `acb8d716640db3650c42164f35b18b3a9d500c5f64c5852f2654300ff7b655bf` | Raspberry Pi 5 Model B Rev 1.1 (1 GB), 2026-12-12, 21:04 to 21:08 Bangkok. Software timing only: stub detector, simulated sensors and pump, loopback Mosquitto broker. 15 of 15 rounds returned code 0; test suite 82 passed, 3 skipped. |

Notes on `pi_20261212T140448Z.tar.gz`:

- It is published unmodified, as the runner produced it. Paths inside it contain the Linux user name of the Pi.
- The link round trip through the local MQTT broker was about 88 ms with default clients and about 44 ms with TCP_NODELAY on the clients. The cause was not investigated in this run, so do not read these values as a general cost of MQTT.
- Not measured: dispensing success, fairness, user behaviour, detector accuracy and speed, real sensors.
- To check it: `sha256sum pi_20261212T140448Z.tar.gz`, then extract it and run `sha256sum -c SHA256SUMS` inside the extracted folder.
