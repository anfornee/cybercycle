# S29 through QZ

**Observed setup** · Merach S29 via iPhone QZ 2.21.6 and DirCon. Speed, cadence and watts are available. The sampled feed omits physical load. A calculated target, transmitted command, acknowledgement and rider-observed load are separate checks.

## First proposed probe

Record versions and current pairing topology. Inspect matching QZ documentation or source for a supported read path. With Zwift closed, use a read-only observer if available. Capture idle, two comfortable effort levels, coast and link loss. Compare timestamps and values with QZ. Record missing fields, update intervals, repeats, units and whether watts are measured or estimated. Check whether subscription itself acquires control. Stop if read access requires unverified writes.

## Resistance gate

All limits are unset and writes disabled initially. Require documented device range, units, direction, step size, command rate, timeout, local override and a tested way to unload. Check the exact model manual and QZ build before live testing. A reported resistance value alone proves no write capability.

- Require explicit rider arming, a single controller and reachable physical stop. Verify independent physical stop and loss behavior under manufacturer-approved test conditions before riding under software control.
- Intersect device limits with a conservative rider range. Bound change per second and update frequency. Reject invalid values and stale grade. Start at verified low load. Compare requested and observed response and latch faults on disagreement.
- Derive finite freshness deadlines from measured timing and validate them against the maximum acceptable response delay. Track each signal separately. Missing heart rate can blank the display. Lost effort, game state or control feedback disarms the session.
- On stop, pause, fault or disconnect, cancel queued writes and release vehicle input. Request verified safe load only while the link is healthy and the operation is supported. Treat lost acknowledgement as unknown load. Alert the rider to use physical controls. Require manual rearm after recovery.

Test frozen data, command rejection, process crash, radio loss and stuck load with simulation first. Block live terrain mode if independent recovery cannot be established.

## Local ride profile

Check the game PID, installed CET logger, fresh QZ samples and absence of a second helper. After any logger change reload CET or restart the game. Keep AutoDrive off. Use the current phone endpoint and private route path. From the repository root in PowerShell, set the variables below from the local setup.

```powershell
python -B -u experiments/route_trial.py $route --live $gamePid --mod $modDir --qz $dirconUrl --rejoin
```

This starts steering and power assistance after the rider toggle. Resistance writes require explicit arming via `--enable-resistance`. Use a fresh capture while parked facing the recorded direction. Toggle the route once. After a parked rejection, stop capture, reposition and start a fresh capture. A disarmed helper requires shutdown and explicit rearming. Verify flat resistance physically after stopping.

Current settings are 60% grade, flat 5, uphill 0.61 and downhill 0.47 per adjusted grade point, levels 1–12. No level 13 opt-in for this setup. For connection refusal verify bike pairing and the DirCon listener on the phone. QZ sample logging in the downhill comparisons used a private per-run recording hook. The standard CLI prints diagnostics and does not create that JSONL replay by itself.

## Phase 2 longitudinal model target (proposed)

Use SI power-balance speed solving so uphill and downhill behavior follows spline grade naturally.

- Rider mass: `90.7 kg` (`200 lb`)
- Rider height: `1.78 m` (`5'10"`) for `CdA` estimate
- Include bike mass explicitly
- Calibrate to flat-road anchors:
	- `165–170 W @ 18–19 mph`
	- `190–200 W @ 20–21 mph`

## Phase 3 resistance mapping safety target (proposed)

- Baseline: `BASE_FLAT_RESISTANCE = 5` (Merach S29 scale `1–16`)
- Grade input: spline `smoothed_grade_percent`
- Enforce bounded resistance rate-of-change and freshness deadlines
- On stale/disconnect/fault, unload to verified safe low resistance and require manual rearm
- Keep explicit rider arming before enabling live resistance writes

### Independent physical recovery · 2026-12-30

Before the first hill trial the rider confirmed prior testing of the physical stop or unload control with QZ disconnected and confirmed it was within reach. Rider-reported evidence. Automatic unload on stale telemetry or disconnect and manual rearm remain open for Milestone 2.

### Steep hill opt-in

Keep the [level 12 cap](../experiments/PHASE1.md#hill-resistance-ceiling). The rider saw 12 then 5 in a standalone test. During the level 13 attempt only 5 was visible. The signed-byte hypothesis remains unconfirmed. Levels 14 and 15 also cross that boundary. Keep the experimental unsigned option off.

Parked projection rejection before drive preserves an explicitly armed clean bridge. A live fault still disables writes. Check actual load manually on release. Target levels in telemetry are calculations. See [hill findings](../experiments/PHASE1.md#ghost-downhill-rejoin-and-resistance).

[Moving retry](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) · Check Resistance OFF on HUD after disarm. Moving preflight rejection preserves prior arming only on a clean bridge. Manually verify flat load after finish.

## Parked switch and first steering row

While waiting for a rider toggle, a clean parked route switch preserves the existing resistance arming state. A previous fault still requires a helper restart and explicit arming. Resistance OFF in the pace display signals unavailable load control. It does not indicate that steering ended or that the bike physically unloaded. See [offline replay](../experiments/PHASE1.md#parked-switch-and-first-steering-row).

## Parked selector and HUD rider review

The rider still sees RES OFF in game. There is no in-session rearm control. Park, stop the trial and capture, check the physical load and exit the helper before restarting Full ride and reviewing the arm prompt. The indicator reports software state. Physical release and deliberate recovery remain [open on the roadmap](ROADMAP.md).
