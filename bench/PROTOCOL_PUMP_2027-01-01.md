# Bench protocol: pump output (draft, 1 January 2027)

Status: draft for review by Maria Rohnonen. No counted run has been made. Earliest counted run: 8 January 2027, and only after she has had this file and the script for at least 3 working days and both are committed to the repository. Changes are made before any counted run, with a new script hash.

Drafted with AI assistance (Claude). Owner and operator: Wuttachai Chumyen.

## Before this protocol (bring-up, not data)
On 1 January 2027 the relay was switched from the Pi once for 2 s: it clicked, the pump ran, water came out and the pump stopped. Nothing was measured.

## Question
How much water does the pump deliver for a fixed relay-on time on this bench setup?

## Setup
- Raspberry Pi 5 Model B, relay channel K1 (active low), IN1 on GPIO27 (pin 13).
- Pump on its own adapter, switched through COM and NO. No cabinet.
- Script: pump_bench.py, SHA-256 0e2f341175665bda42ace36c632c9a9bf98150e711649d10a1596e70e053ac17
- Same pump, adapter, tube, outlet height and containers for the whole run. The reservoir is refilled to one mark before every trial.

## Procedure
- Relay-on times 2, 5 and 10 s; 10 trials each; order 2, 5, 10 repeated 10 times. One run of 30 trials.
- Water is weighed on a digital scale: empty cup tared, pump run, 5 s for drips, net mass typed in. 1 g is taken as 1 mL (assumption).

## Reported
- Per relay-on time: mean, standard deviation, minimum and maximum of the mass, all 10 trials.
- Least-squares line of mass against set time over all 30 trials (slope = flow rate; intercept = start/stop offset).

## Rules
- No trial is dropped or repeated. A spill or typing error is noted by hand with the trial number and the logged value is kept.
- An interrupted run is not data; its log is kept and the reason written down.
- A photo of the setup and the raw log are kept.

## Not claimed
Accuracy of a dispensed volume in a real dispenser, behaviour with a cup detector or the agent software, long-term operation, or other pumps.
