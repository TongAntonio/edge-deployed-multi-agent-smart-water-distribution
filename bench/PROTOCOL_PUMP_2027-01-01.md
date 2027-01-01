# Bench protocol: pump output (draft 2, 1 January 2027)

Status: no counted run has been made. The earliest date was 8 January 2027, after 3 working days for review by Maria Rohnonen. On 1 January 2027 at 19:03 (Bangkok) she replied "Pump protocol: I am fine with an earlier run", so the run may be made earlier. Her reply does not say whether she has reviewed this file or the script. The script is unchanged. Changes are made before any counted run, with a new script hash.

Drafted with AI assistance (Claude). Owner and operator: Wuttachai Chumyen.

## Before this protocol (bring-up, not data)
On 1 January 2027 the relay was switched from the Pi once for 2 s: it clicked, the pump ran, water came out and the pump stopped. Nothing was measured.

Change from draft 1: volume is read from a graduated measure instead of weighing on a scale.

## Question
How much water does the pump deliver for a fixed relay-on time on this bench setup?

## Setup
- Raspberry Pi 5 Model B, relay channel K1 (active low), IN1 on GPIO27 (pin 13).
- Pump on its own adapter, switched through COM and NO. No cabinet.
- Script: pump_bench.py, SHA-256 37dd58998128a3169a823f2a69061edc1357df8e2f58533e7f0ef8d65d067639
- Same pump, adapter, tube, outlet height and containers for the whole run. The reservoir is refilled to one mark before every trial.

## Procedure
- Relay-on times 2, 5 and 10 s; 10 trials each; order 2, 5, 10 repeated 10 times. One run of 30 trials.
- Water is measured by volume: the pump runs into an empty graduated measuring cup or cylinder, 5 s for drips, the level is read at eye height on a level surface and typed in as mL. The size and smallest mark of the measure are logged. The same measure is used for all trials.
- A reading between two marks is taken to the nearest mark.
- Change made before any counted run: water is collected in a plastic bottle and poured into the graduated measure straight after each trial. Water left in the bottle is not measured. This replaces running the pump straight into the measure.
- Change made before any counted run, replacing the graduated measure and the pouring step above: the receiving bottle is weighed on a digital kitchen scale. Before each trial it is emptied, shaken out and the scale is zeroed (tared) with it. The mass in grams after the drip wait is typed at the script's mL prompt, taking 1 g as 1 mL with no temperature correction. The scale and its smallest step are entered at the measuring cup/cylinder prompt. Reason: the only marked bottle at hand has marks 100 mL or more apart.
- Change made before any counted run, replacing the three volume-measuring lines and the weighing line above (no kitchen scale is available): water is collected in a plastic bottle with printed marks at 100, 200, 300, 400, 500 and 760 mL. After the drip wait the bottle stands on the same level surface and, read at eye height, water is added until the surface reaches the next mark (or stays as it is if already on a mark). Pumped volume = that mark minus the added volume, typed at the script's mL prompt. The water is added with a separate container marked in steps of 10 mL or smaller; its type and smallest step are entered at the measuring cup/cylinder prompt, and the same one is used for all trials. The bottle is emptied and shaken out before each trial. The bottle marks have not been calibrated.

## Reported
- Per relay-on time: mean, standard deviation, minimum and maximum of the volume, all 10 trials.
- Least-squares line of volume against set time over all 30 trials (slope = flow rate; intercept = start/stop offset).

## Rules
- No trial is dropped or repeated. A spill or typing error is noted by hand with the trial number and the logged value is kept.
- An interrupted run is not data; its log is kept and the reason written down.
- Change made on 2 January 2027 at about 00:50 (Bangkok), DURING the first run, after the first few measurements had been taken and seen. It replaces the rule above: a run may be paused and continued with `pump_bench.py resume <log>`, because 30 measurements are too many to do in one sitting. Logged values are kept unchanged; none is repeated or dropped; a measurement with no logged value is done again. Same pump, adapter, tube, outlet height and containers; the tube is primed again if it has drained, and this is noted by hand. The log marks each resume with the time, the number of measurements already logged and the script hash. The run is data only when all 30 are logged, and the pause is reported with the results.
- New script SHA-256 for resumed parts: fddbbe75e918b8141b0c4a8b9e9e76807b996af9ed463a1f550ca81b4f513bac. Measurements before the first resume were taken with 37dd58998128a3169a823f2a69061edc1357df8e2f58533e7f0ef8d65d067639. Relay timing, order and values asked for are unchanged.
- A photo of the setup and the raw log are kept.

## Not claimed
Accuracy of a dispensed volume in a real dispenser, behaviour with a cup detector or the agent software, long-term operation, or other pumps.

## Rules for run 2 and later (written on 2 January 2027, after run 1 and before run 2)
Run 1 (log pump_20270102_001100.csv) finished all 30 measurements. The owner reports that on some of them the relay clicked but the pump did not run, or did not run fully; which ones was not noted. Run 1 is kept unchanged, is not used as a flow rate, and is mentioned with any later result. The fault is to be checked and fixed before run 2; the script below does not fix it.

These rules replace "No trial is dropped or repeated" for later runs only:
- After each pump action, and before the volume is measured, the operator answers whether the pump ran for the whole time (Y/N), judged by its sound and vibration. An odd volume is not a reason to answer N.
- Every attempt is logged, with its volume, including those answered N.
- After an N the operator may run the same trial and time again (Y/N).
- Statistics and the fit use only attempts answered Y. The number of N attempts out of all attempts is reported. A time with fewer than 10 full runs is reported with its actual count.
- New script SHA-256: 83f3c792d93305772e5bb47cf3192827d2454e2527bf6846471d87e784a2533f
