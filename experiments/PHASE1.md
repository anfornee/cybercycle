# Phase 1 · Local test notebook

## V15 recorded loop · Live steering pending

GOG 2.51, controller motorcycle, rider reports no traffic contact and mostly holding lane. 898 mounted samples over 100.358 s with AutoDrive off. Log reported no errors or drops. Horizontal length 824.58 game units, finish within 0.72 of start. Use a single traversal. Progress stays local to prevent snapping to the finish. Retain ignored local-data/long-route-01.json and separate pose and speed files for replay. Never commit raw ride files.

### Offline checks

Run `node experiments/route.mjs local-data/long-route-01-poses.txt local-data/new-course.json` with an unused destination. Run `python -B experiments/route_trial.py local-data/new-course.json --ease` to test pacing without keys. Omit --ease for constant speed. Add --first to truncate to the live section. Speed is in raw game units per second. Do not apply a dashboard conversion. Run `python -B -m unittest discover -s tests -p "*test.py"` and `node --test tests/*.test.mjs`.

Projecting recorded poses back onto the derived path reached progress 821 with maximum sampled lateral error 0.328. The offline projection check capped speed at 12 and sent no input. Constant speed 8 on center lost tracking around 163. With bend easing all 27 simulated cases completed through progress 821, testing cruise speeds 5, 8 and 11, starting offsets -1, 0 and +1 and assumed steering gains 0.30, 0.38 and 0.46 degrees per tick. The simulator assumes forward motion, a delayed yaw response and a known road elevation. No traffic, game dynamics or automatic braking modeled.

### First section procedure

Install V15, reload CET, bind CyberCycle: toggle recorded route trial to an unused key and close the overlay. Do not run the old pulse helper concurrently. From the repository run `python -B -u experiments/route_trial.py local-data/long-route-01.json --shadow PID --mod MOD_DIRECTORY` with the game PID and CyberCyclePose folder. Preview mode only observes. For an explicitly armed steering test use --live in place of --shadow. Start near the beginning of the recorded straight within the first 60 units, aligned on the same road, mounted with AutoDrive off. Start pose capture then toggle the route once. Manual throttle only. Steer with the controller, brake, open CET or toggle again to cancel. End capture once stopped. A fresh session is required to retry.

The test ends near progress 222 on the straight after the first right. The rider must brake and resume steering. No automatic stop, throttle, resistance or traffic handling. Release on focus loss, keyboard takeover, stale telemetry or missing path. The manual speed limit is 9 raw units. HUD pace advice is approximate. Verify route-results.txt, driving-events.txt, TurnX release and manual takeover. Clear local trial files after review. Offline mocks passed telemetry and rider override. Actual input authority during sustained riding remains unverified.

## V14 angle and speed return · Live validation pending

GOG 2.51, manualV12 reference. Reload CET with the V14 logger and use the matching Python pair helper. Record from the hotel sign, ride parallel with a small lateral offset, trigger one five-second window and end capture after stopping. Compare TurnX duration, heading and side 2.58 s after return release before any manual steering. Let the helper exit and keep ride files private. Clear reviewed traces locally.

Using the two captures, the estimated net heading gain per nominal 10 ms tick is ((4.80 - 2.14) + (6.45 - 2.51)) / 22 = 0.30 degrees at the comparison horizon. Compute desired approach angle as atan(remaining offset / (raw speed × 2.58)). Divide the difference from the current approach angle in degrees by the gain and round to 10–14 ticks. Only use the fit at raw speeds 8–9. Else keep 10 ticks. First tap stays at 12 ticks. Timing is nominal.

Lua 5.1 mocked both requests using the recorded geometry and speeds with file writes intercepted. The helper chose 120 ms at 8.49, slope 0.0839 and gap 0.457, and 140 ms at 8.54, slope 0.1131 and gap 0.595. This verifies selection only. Simulated input tests checked mirrored turns, bounds, malformed messages and focus loss. The trial cannot establish continuous tracking or hardware control.

## Manual V12 line · Recovery duration trial pending

GOG 2.51, V13 logger. On the paired capture the 101 ms return reduced heading by 3.69 degrees from 19.023 to 19.904 s at initial return speed 8.49. Estimate incremental response by scaling that angle per millisecond above the nominal 100 ms, ramping over 350 ms from release at 19.091 s. Integrate the difference in heading tangents over recorded along-distance with trapezoids. This assumes unchanged speed and linear extra yaw response. At 21.671 s observed side was +0.353. Projected offsets for 110, 120 and 130 ms were +0.201, +0.049 and -0.102. At 120 ms, scaling incremental gain by 0.7–1.3 yielded +0.140 to -0.042. These are counterfactual estimates from one ride.

Repeat the same paired trial using the temporary manual line. Check the recovery request speed in driving-events.txt. Only raw 8–9 selects 12 nominal 10 ms ticks for the return. Otherwise expect 10. Compare TurnX duration, angle and side at equal elapsed times and record any manual intervention. Let the helper exit and keep trial files private. Remove local trial traces after review.

## V12 guide compatibility · Live visibility passed

Rider confirmed the HUD worked in game after the V12 update. Moving alignment and heading recovery remain separate checks.

GOG with CET 1.40.0. V11 captured the ride but CyberCyclePose.log repeatedly reported a missing bit global at init.lua:319. V12 combines disjoint ImGui flags by addition. Lua 5.1 replay with bit disabled and mocked ImGui produced 121 line samples and 38 hints across 159 mounted poses. Wrong heading, off-route and stopped capture checks passed. Installed hash matched.

Reload CET mods, close the overlay and toggle pose capture while parked on the motorcycle. Expect either a top-center marker or a location or heading hint. Stop capture to hide it. If absent check latest Capture v12 guide error and the CET console. Keep local traces private and remove after review.

## V11 line guide · Live draw failed

GOG 2.51, reload CET and close overlay. Start capture mounted near the hotel sign in the recorded direction with AutoDrive and the helper off. Check the top-center line, motorcycle caret and relative heading during a manual straight ride. Stop capture to hide the guide. On failure check CET console, reload previous logger if needed and remove local traces after review.

Lua 5.1 mock with the recorded traces displayed the guide for all 180 reference poses. At 39.734 s the paired ride showed line 1.2 to the right. At 42.146 s it showed 0.9 left while still aiming right. The other ride showed 4.0 right at 8.560 s. Off-route suppression passed. This tests UI calls with a mock and leaves actual rendering unverified.

## Offline baseline

Windows, Node 22.23.2. From repository root run `node --test tests/phase1.test.mjs`. Three checks passed. The simulated bike preserved zero and disconnected status and excluded the device ID. The ideal game followed a synthetic sine road within 0.2 model units and stopped after the finish. Dropping commands at five seconds stopped it before 22 units. The 500 ms expiry is synthetic. Direct curvature authority, constant braking and uninterrupted updates are assumptions. No files to clean up.

## Local Cyberpunk mod loop

1. Record PC game version and storefront. Locate the folder containing bin/x64/Cyberpunk2077.exe via the launcher's browse installed files option. Use a separate manual save. Follow the [CET installation guide](https://wiki.redmodding.org/cyber-engine-tweaks/getting-started/installing) for a compatible release. Verify the overlay opens and note its version. Close the game before copying files.
2. Copy the entire [CyberCyclePose folder](../game-mod/CyberCyclePose/init.lua) into the game's bin/x64/plugins/cyber_engine_tweaks/mods directory. Check that CyberCyclePose/init.lua is directly underneath mods. Edit the repository copy and copy it again after edits. Use CET's Reload all mods in a quiet test session or restart after changes. Reload affects other Lua mods too.
3. Load free roam. In CET Bindings assign an unused key to CyberCycle: toggle pose capture. Close the overlay. Start on foot, toggle once, mount a parked motorcycle, ride slowly along a clear stretch with both bends, stop, dismount and toggle off. Manual driving is for developer reference capture only.
4. Inspect the CET console for CCPose lines. Expect unmounted, then elapsed update seconds and six values (position XYZ and forward XYZ), then unmounted. Check stationary jitter, changes in heading and discontinuities. Save a local copy before reloading. If an API fails, the logger stops on error. Record the error and version. Verify logs before relying on them for trace export.
5. Exit and remove only the copied CyberCyclePose folder to uninstall. For a separate baseline try stock AutoDrive with a pin on that same road. Record whether it engages on the chosen motorcycle and takes both bends consistently. See [next control gates](../docs/GAME_INTEGRATION.md).

## QZ observer

Use Node 22.23.2 on a trusted local network. Record QZ version, host, S29 firmware if known and sensor sources. Close Zwift. Verify the installed build offers passive workout events. Use the actual QZ server address and port from its settings or advertised _qzws._tcp.local. service. Replace HOST and PORT below.

```powershell
New-Item -ItemType Directory -Force local-data
node experiments/qz.mjs ws://HOST:PORT/ 90 > local-data/qz.ndjson
```

The observer sends no application messages. Only selected fields and monotonic receipt time in milliseconds are printed. Follow the [hardware procedure](../docs/HARDWARE_INTEGRATION.md). Note elapsed times for idle, two efforts, coast and bike disconnect with QZ still running. Compare values with the display. Repeated watts after disconnect require investigation. Empty output may indicate a different schema or disabled server. Keep captures local and delete after analysis. Restore changed QZ settings.

## Live evidence pending

### V18 parked startup gap and stop reason visibility · Installed, live retry pending

Route helper now allows larger parked pose-clock discontinuities before first throttle while preserving moving and in-motion gap checks. CET now propagates `OFF | reason` messages even when the final status timestamp is older than the normal 0.5 s guidance window, so `Helper silent` does not mask a known stop cause from the helper.

### V19 helper-silent startup abort · Patched from logs

Latest `driving-events.txt` showed `route preview=false` at 5.105 and `route stop Helper silent` at 6.102, while `route-status.txt` only contained one waiting row. This indicates status updates stopped before OFF reason publication. The route helper now retries status-file writes when Windows file sharing briefly blocks updates, avoiding premature helper silence during parked startup.

### V20 low reported speed during motion · Patched

Recent captures showed large world-position changes while reported vehicle speed stayed near zero. That prevented steering engagement because startup stayed in `Waiting for manual throttle`. The helper now derives a fallback control speed from position delta over time when reported speed is below start threshold but movement is clear. Live speed limits still apply to the effective control speed.

### V21 live route alignment feedback on HUD · Patched

Live route status now reports line alignment while steering is active: `On line` or `Line X.X to LEFT/RIGHT`, plus turn-tap intent when a steering pulse is requested. This gives a direct confirmation that the bike is on the recorded route and whether correction is being requested.

### V22 helper connection timeout on route start · Patched

If route trial starts but no helper acknowledgments arrive, CET now exits quickly with `Helper not connected` instead of holding `Waiting for manual throttle` indefinitely. This distinguishes alignment or throttle issues from a missing or stopped Python helper process.

### V23 aggressive cornering authority tune · Installed

After a successful run that needed significant slowdown to hold the right turn, steering authority was increased for live route trials: shorter lookahead, faster tap cadence, stronger side-error bias and higher maximum tap duration. This is intended to reduce the need to slow down through the first 90-degree right while keeping manual throttle and brake ownership.

### V24 removed route-trial speed cap stops · Installed

Live steering no longer exits for exceeding the prior route speed ceilings. The helper now requires only positive throttle engagement and continues correction at higher riding speeds. CET route publishing also no longer stops on high speed; it now only rejects invalid negative speed samples.

### V25 tap-timeout interruption at high authority · Patched

With aggressive tap durations, the telemetry watchdog could expire mid-pulse and raise `Interrupted tap` despite valid steering execution. Pulse continuity now ignores only the telemetry-timeout condition during an in-flight tap while still enforcing focus, ESC and manual keyboard override checks.

### V26 stale-sample threshold at right turn · Patched

At the same 90-degree right where long tap sequences occur, helper exits shifted from `Interrupted tap` to `Stale sample or override`. Telemetry age and timeout thresholds were widened to tolerate high-load pulse windows while still rejecting truly stale samples and focus or manual overrides.

### V27 telemetry-timeout watchdog split and extended · Patched

At the right-turn hotspot, `Override, focus loss or telemetry timeout` still triggered despite active steering. Timeout handling now uses a dedicated `last_seen` watchdog with a longer grace window, separated from per-sample age validation. Focus, ESC and keyboard override checks remain strict.

### V28 adaptive aggressive correction for high-speed turns · Installed

Steering now scales correction authority with combined side error and speed. In aggressive conditions it shortens lookahead, increases side-error steering bias, lowers tap trigger threshold and allows larger tap durations up to 22 ticks. This is tuned for downhill and winding sections where sustained correction is expected.

### V29 hard guardrail with elastic grace zone · Installed

To prevent overcorrection from dropping the route while preserving strong recovery, steering now uses a two-zone lateral policy: an elastic grace zone for proportional correction and a hard lateral guardrail that ends the trial if exceeded. Tap authority scales up primarily outside the grace zone and is capped near center to reduce line-crossing overshoot.

### V30 speed-banded correction profiles through 60 mph equivalent · Installed

Hybrid steering now uses speed-banded profiles (roughly 15, 30, 50, 60 mph equivalent) to scale lookahead, path-angle gain, lateral-error gain, damping and maximum tap authority. This keeps correction responsive at higher speeds while preserving smoother centerline behavior at lower speeds.

### V31 pure-pursuit + cubic grace + speed-damped PD + slew/EMA · Installed

Auto-steer now follows a four-stage pipeline: speed-scaled lookahead target selection, cubic elastic grace shaping of angle error, speed-damped PD steering output, and frame-rate-independent slew-rate plus exponential smoothing for stick state. Existing route lookup and key injection hooks remain in place. Tunable constants are exposed at the top of `route_trial.py`.

### V32 spline rail-assist and telemetry state scaffold · Installed

Added an end-of-step rail-assist pass over spline projection data: elastic lateral pull, hard lateral clamp inside guardrail width, yaw alignment toward route tangent, and optional corner speed-cap toggle. Added per-frame `TelemetryState` fields derived from spline math: route distance, elevation, smoothed grade percent sampled 8m ahead, and ground speed along route tangent.

### V33 analog steering milestone and QZ bridge wiring · Installed

Latest live capture reached `route stop End of steering section` with continuous `vgamepad` steering. Added a minimal QZ WebSocket bridge for inbound speed or watts to analog trigger throttle and outbound grade updates from spline telemetry with `0.5%` deadband and `~1s` rate limit.

#### V33 run profile snapshot

Historical GOG setup. Use the [current local ride profile](../docs/HARDWARE_INTEGRATION.md#local-ride-profile) with the current game PID, CET mod folder, phone endpoint and a private recorded path.

Observed helper startup output: `Live steering waiting for route toggle`.

#### V33 DirCon startup order note

Observed failure mode after helper restart: repeated `DirCon connect failed: [WinError 10061]` while the phone still replied to ICMP ping. `Test-NetConnection $phoneAddress -Port $dirconPort` returned `False` until QZ was fully restarted and reconnected to the bike. After QZ reconnect, the same port test returned `True` and the helper resumed normal `DirCon connected` startup. Treat this as an order-of-operations gate: confirm QZ + bike are active and port 36866 is listening before route trial launch.

### First live section · Self-interruption reproduced and patched

GOG 2.51, V16, game foreground. Trial at 14.770 s, live acknowledgment 14.852, throttle 18.541. Last helper decision at 19.154 s, speed 1.72 and three right ticks. TurnX +1 at 19.178 then 0 at 19.204 with Interrupted tap. Nine decisions, peak error 0.142, progress zero. The availability check counted its own D key. On exit the hotel guide resumed. No evidence of throttle causing the cancellation.

V17 installed and verified. Helper ignores only the direction it currently holds during that pulse. Mocks checked both directions, keyboard overrides and releases. Lua mock preserved the OFF reason. Reload CET, start a fresh pose capture and toggle the route once after live helper authorization. Verify repeated taps and release on the first straight before evaluating the bend. Stop capture and let the helper exit. Keep local traces private and remove after review.

### V15 manual preview · Override diagnosed, offline turn recovered

Rider manually drove the first right. At 11.715 s the 0.0703 stick magnitude exceeded the 0.05 manual takeover threshold. The preview exited after 33 decisions at progress 7.51, peak error 0.277, three proposed right taps and no key output. Capture continued to 44.258 s, 392 samples. No input errors, queue errors or drops.

Replay the latest mounted poses and drive samples at recorded elapsed times starting at the 5.193 s route toggle. Use Follower on the first 226 points with no key output, including the observed raw speed above the live cap. First sustained right sequence at 26.368 s versus positive left_stick_x at 26.601 and TurnX at 27.043. First left correction at 29.877 while TurnX was still +0.2078, then neutral at 29.898. Peak absolute rider offset 0.871 between progress 140 and 180. Projection reached 222.09 at 37.337. Simulating the first section at steady 5 completed for three assumed steering gains 0.30, 0.38, 0.46. At 8 only 0.46 completed. No simulated keys were delivered.

V16 confirms Preview before allowing manual steering and braking. Preview-only rows are rejected by live mode. First live trial must retain rider takeover and the existing speed cap. Reload V16 and verify installed mode in the next capture. Keep traces local and delete after review.

### V14 first three runs · No eligible pair

GOG 2.51, manualV12. Three captures at 21.217, 20.165 and 15.890 s. First window opened at 9.109 s near the line then exceeded the speed limit and passed the section at 12.763. Second opened at 7.536 and marker at 11.212 cancelled it. Third opened at 5.681 and passed the section at 10.578. All 45 sampled speeds in the third window exceeded 9. No start or recovery request, zero logged errors or drops. Helper stopped after review. Keep files local and remove after analysis. Repeat aiming for steady HUD In range at a parallel offset.

### V13 manualV12 tuned pair · Live timing confirmed, residual drift

Marker at 8.499 s. Left request at 8.729 s, side -1.52, speed 8.06. TurnX -1 at 8.764 then neutral at 8.896. Opposing request at 9.907 s at speed 8.54. TurnX +1 from 9.926 to 10.053 s (127 ms). Helper confirmed both releases and exited. No errors or drops. Next steering input at 13.161 s. Interpolate the temporary line offset between poses. Within ±0.25 from about 10.78 to 12.13 s, crossing at 11.50 s. At 2.58 s after release side was +0.455 and heading +2.51 degrees versus +0.353 and +2.14 previously. Larger initial offset and steeper approach prevent a controlled duration comparison. Keep traces local and remove after review.

### V13 temporary reference · Live pair reached the line

GOG 2.51. Manual ride with manualV12 reference. Marker 16.832 s, left request 18.526 s at side -0.67 and raw speed 8.07. TurnX -1 at 18.561 and neutral at 18.691. Right request 18.970, TurnX +1 at 18.990 and neutral at 19.091. Helper confirmed both releases and exited. Zero logged errors or drops. Heading relative to the fitted line declined from +4.97 degrees at 19.023 to +1.28 at 19.904. Offset reached +0.006 at 20.686 then +0.353 at 21.671. No subsequent TurnX in this capture. Rider reported good correction. Keep reference files and remove trial logs after review. Evaluate residual heading offline before repeated actuation.

### V13 manual reference · Installed, paired ride pending

GOG 2.51. Saved the original 180 mounted poses and latest 187 mounted poses separately under ignored local-data. Switch activeReference to original and reload CET to restore the original chord. The manualV12 fit uses 77 points from 12 through 75 units along that chord. Signed offset = 2.0789453 - 0.0055728444 × along. Normalize perpendicular error and heading in the shifted frame while keeping the original height and test endpoints.

Lua 5.1 replay placed 77/77 within ±0.25 (mean absolute offset 0.067, maximum 0.185). Simulated one-unit offsets produced mirrored start and return requests. Installed file hash matched. Reload mods, record manual riding slightly offset and parallel, use the marker once in pair mode. Check Capture v13 reference=manualV12, releases, residual heading and drift. Let the helper exit and remove local trial traces after review. Preserve both reference files.

### V12 manual guide ride · Consistent left offset

Latest 20.301 s capture had 187 mounted poses with AutoDrive off and zero logged errors or drops. Installed logger hash matched. Apply routePose to samples 12–75 units along the straight. All 77 were left of the HUD chord, mean 1.842, median 1.899, range 1.485–1.976. None inside the 0.25 alignment band. Maximum absolute chord heading error 1.73 degrees. Keep trace local and remove after review. Check reference placement before tuning steering.

### V10 paired recovery · Both taps verified, alignment incomplete

GOG 2.51, two manual captures. First run had two rider overrides then a marker at 39.549 s. Right requested at 39.778 s, TurnX +1 from 39.809 to 39.945. Left requested at 40.262, TurnX -1 from 40.293 to 40.398. Helper confirmed releases and exited. Chord heading changed from -7.02 degrees at 40.368 to -3.98 at 40.795. Interpolated signed offset from the original 180 poses went from +1.213 at 39.734 to +0.045 at 40.999, -0.038 at 41.102 and -1.272 at 42.687. Next TurnX at 45.985. Second run expired at 9.670 s outside lateral limits. Neither logged errors or drops. Keep logs local for replay then remove after review. No repeat ride required before offline tuning.

### V10 pinned AutoDrive comparison · No transition

GOG 2.51, rider reported a similar stretch. Manual pin tracked from 0.017 s. AutoDrive first true at 2.242 s and first false at 24.380 s. Of 301 paired samples, 206 showed engagement with peak raw speed 25.10. Both traffic flags stayed false across the full 32.282 s. No errors or drops. Keep traces local and clear after review. Test a different road only as a separate coverage check.

### V10 manual lane to shoulder · No transition

GOG 2.51, rider reported riding along the road then pulling onto the shoulder. AutoDrive off throughout. Latest Capture v10 logged inLane=false trafficSlot=false at 0.018 s, no transitions or unavailable status through 40.143 s. 370 matched poses and speed samples, maximum gap 0.117 s, cumulative 3D travel 309.78 world units. No errors or drops. No independent shoulder timestamp. Keep traces local and remove after review. Compare with pinned AutoDrive as a separate control.

### V10 rider window and lane observation · Installed, live trial pending

GOG 2.51. Reload CET. With the helper off, toggle capture while riding manually from the sign. Inspect Capture v10 lane changes in driving-events.txt. Unknown or constant flags do not establish boundaries. For paired testing start a fresh capture with --pulse pair helper and tap the marker once with stick centered. Second press cancels while waiting. Five seconds to qualify, one pair maximum. Brake or steer to override. Stop capture and remove local traces after analysis.

V9 replay using recorded poses and speeds with simulated marker times and mocked writes: a 33.021 s start skipped the slowing section. A 55.744 s start qualified right at 57.230 s, speed 6.47 and offset +0.95. Live input and resulting trajectory remain unverified. Lua checks also covered cancellation, timeout and manual override.

### V9 straightening trial · Recovery skipped

Manual controller coast on the same hotel straight. RIGHT requested at 33.890 s with raw speed 5.43. TurnX +1 at 33.935 and neutral at 34.068. Recovery aborted at 34.591 s outside limits. Speed fell from 3.26 to 2.87 between 34.517 and 34.621 s, bracketing the minimum of 3. No second helper tap. Interpolated original trace offset fell from 1.505 at 33.890 s to 1.096 at 35.871 s and 0.983 at rest at 39.270 s. Chord heading went from -1.29 to -5.46 degrees at 34.621 s. No errors or drops. Helper exited. Keep local traces for replay and remove after review.

### V9 Las Palapas heading recovery · Live trial pending

GOG 2.51. Reload CET and repeat manual capture near the first quarter of the hotel sign straight. Run steering_pulse.py with PID, mod directory and --pulse pair. One marker permits an initial 120 ms correction then at most one opposing 100 ms request. Require observed TurnX and release, approach angle, speed and segment checks. Cancel on brake, new steering input, interrupted updates, changed vehicle or timeout. Compare heading and lateral error after the second release. Stop capture and check both key releases. Delete local traces after review.

Lua replay of the earlier ride selected right at 26.119 s, then left at 27.099 s (side +0.455, inward slope 0.0772). This validates timing only. Missing release, rider override and timeout checks passed. Python mocks covered mirrored pairs, repeated and orphaned requests and focus loss.

### Las Palapas correction · Single tap passed

GOG 2.51. Rider saw RIGHT requested at 26.119 s, along 74.52, side +0.97 and speed 6.76. TurnX +1 at 26.164 s and neutral at 26.294 s. Helper confirmed release and exited. Three earlier skips and three duplicate requests suppressed. No errors or drops. Interpolating the original 180-point reference by horizontal progress gives +1.058 at 26.134 s and +0.066 at 27.734 s before the next left input at 27.825 s. Heading relative to chord changed from -0.29 to -3.86 degrees. Later corrections confound settling. Keep traces local and remove after review. Next test heading recovery separately.

### Las Palapas feedback retry · Installed

First ride recorded nine skipped presses without errors or drops. At 18.505 s the nearest sample was 2.02 units left at 9.7 raw speed. Earlier samples near 14.6 s showed 1.6 left at 6.7. Waiting helper was disarmed. Reload CET, start capture at No Vacancy and check the start notification. Try the marker about a quarter down the line. Compare HUD, logged request, TurnX and heading. A request is not delivery confirmation. End capture and let the helper exit or expire. Remove traces after review.

Lua 5.1 mocks checked both directions, alignment, speed, offset, segment end, inactive capture and duplicate suppression. Installed hash matched. Live HUD visibility pending.

### Las Palapas one-shot · Reference accepted, live correction pending

GOG 2.51 controller, departing No Vacancy sign. Latest trace: 180 mounted samples over 19.165 s, horizontal distance 105.78, rise 1.38, maximum absolute offset 0.266 from the endpoint chord. Retain the local reference until comparison, then remove local traces. Lua mock replay at raw speed 7 skipped all 180 samples. Mirrored offsets selected the opposite direction. Speed and segment rejection passed. Mock Windows dispatch sent one paired press and release per direction.

Reload CET, repeat in the same direction with AutoDrive off, recording mounted. Press the marker once while coasting parallel and about one unit off the original line. Invoke steering_pulse.py with the current game PID, mod directory and --pulse route. Only along distances 12–75 and raw speeds 4–9 qualify. The 18-unit projected lateral error must be 0.65–2 in magnitude. Compare actual heading and cross-track error before and after release. Skipped taps require log review. No automatic countersteering. Stop capture and let the helper exit or expire.

### Right pulse · Pass, GOG 2.51

Marker 8.094 s, TurnX +1 at 8.146 s then zero at 8.271 s. Helper confirmed release and exited. No errors or drops. Interpolate XY heading at TurnX onset and 0.55 s later for both trials. Left +4.03 degrees at initial raw speed 7.31, right -3.70 at 6.71. One second changes were +4.25 and -3.99 degrees. Different starting speeds limit symmetry conclusions. The earlier 4.1 degree estimate used nearby samples.

GOG 2.51, reload CET and repeat the left coast trial with space to the right. Use --pulse right after PID and mod directory. Expect TurnX +1 then zero and decreasing XY heading. The helper expires after five minutes or one attempt. Remove local request after review. Mock confirmed D down/up and opposite request rejection. Lua syntax passed and installed hash matched.

### Apostrophe live left pulse · Pass, GOG 2.51

Manual coast with AutoDrive off. CET marker and request at 10.348 s. TurnX reached -1 at 10.411 s and returned to 0 at 10.534 s (123 ms). Helper exited after release. XY heading rose from -140.79 degrees at 10.471 s to -136.67 at 11.014 s as raw speed decreased from 7.11 to 5.30. Rider observed a turn. No logged errors or drops. No right pulse or continuous tracking tested. Helper disarmed after one attempt. Keep files local and remove after review.

### Apostrophe one-shot · Installed, live motion pending

Parked CET marker appeared once at 2.285 s. Reload CET after updating the logger. Use python -B experiments/steering_pulse.py PID MOD_DIRECTORY --pulse with the current game PID and CyberCyclePose folder. Record a straight coast with AutoDrive off and tap the bound marker once while mounted as driver at 1–12 raw speed. Check driving-events.txt for pulse requested and compare with heading and TurnX. The helper waits five minutes and exits on one attempt. Remove pulse-request.txt after review. The marker can still record without a listener.

Lua mock rejected idle, excessive speed, AutoDrive and inactive capture. Python mock verified stale rejection, check-only and one down/up pair. Installed hash matched. No controller brake detection by the external helper.

### CET marker · Pending

The parked Python check eventually detected F7 in focus and exited without sending input. Reload CET, bind steering test marker to an unused key and tap once while recording parked. Stop and verify one steering-marker in driving-events.txt. Keep traces local and delete after review. This binding only timestamps a request.

### F7 trial · Trigger unconfirmed

The helper was still waiting after the 34.856 s capture and was stopped manually. No pulse was issued. The logger captured controller TurnX including a positive turn at 19.804 s. This run cannot establish synthetic steering authority. Keep logs local and clear after review. Use python -B experiments/steering_pulse.py PID --check to verify foreground and F7 detection parked. Only --pulse enables steering.

### Single keyboard steering pulse · Live validation pending

GOG 2.51, V8 mounted logger and Windows Python. Verify vehicleSteerLeft maps to A. Run python -B experiments/steering_pulse.py with the running Cyberpunk PID. In free roam with AutoDrive off, capture a slow straight coast with stick centered and tap F7 once. Allow space on the left. Brake manually and end capture. Expect negative TurnX, neutral and increasing XY heading. Check pose even if controller actions are silent. The helper exits after one attempt or five minutes. Remove local traces after review.

Mocked Python checks passed foreground rejection, normal release, focus loss and interrupted wait. Windows delivery and game response still require the live trial.

### V8 moving controller trace · Direction check passed

GOG 2.51, manual motorcycle controller ride over a hill. Latest elapsed block contained 431 mounted poses and 164 TurnX changes. Maximum mounted gap 0.123 s. Compare atan2(forward.y, forward.x) changes against held action values. Negative TurnX accompanied about 28 degrees left from 11.8–15.8 s. From 15.8–21.6 s heading changed about one degree while Z increased 13.1 units. Positive input accompanied 87 degrees right from 23.6–27.6 s, then negative input accompanied 72 degrees left from 33.5–39.3 s. Zero recorded errors or drops. Local traces can be removed after review. Lane position and synthetic input response remain unverified.

### V8 isolated stick retry · Pass

GOG 2.51, parked motorcycle, left then right stick sweep. Earlier attempt used triggers per rider. TurnX reached -1 at 2.349 s and zero at 4.405 s, then +1 at 6.083 s and zero at 8.199 s. Corresponding left_stick_x samples were -0.9949 and +0.9620. Zero errors or drops. Keep traces local and remove after analysis. Compare moving heading with TurnX next.

### V8 controller check · Partial

Latest 15.537 s capture showed left_stick_x at 14.219–14.263 s with values 0.0360, 0.2341 and 0. No negative or full-scale horizontal sample. Decelerate and Accelerate reached 1 at 4.307 and 8.448 s respectively. Raw speed ranged from -1.72 to 3.64. Zero reported errors or drops. Repeat with only the horizontal stick and no triggers. Keep logs local and remove after review.

### V7 controller reference and V8 parked check

GOG 2.51, controller ride around stopped cars. Latest pose block yielded 428 poses, 328.88 horizontal units and 369 previews. V7 reported 37 Accelerate and four Decelerate changes with zero input errors. No steering action passed the filter. Preserve as an avoidance trace only. Clear local logs after review.

V8 installed with matching hash. Lua 5.1 mock passed unknown axis, zero release, cutoff and 500 extra row bound. Reload CET, park mounted, capture left stick left, center, right, center within 15 seconds. Verify signed action changes in driving-events.txt. If silent, compare rolling slowly before ruling out the callback.

### V7 recorded steering reference · Installed

GOG 2.51, CET reload while mounted, inspect driving controls, record a manual slow straight, gentle bend and straight exit with AutoDrive off. Note control device and bend direction. Stop capture after coming to rest. Compare driving-events.txt steering actions against pose heading and driving-api.txt input types. Delete local traces after review.

Run node experiments/route.mjs with the path to captures.txt. The latest pre-V7 trace produced 170 offline curvature estimates from 197 poses using eight horizontal world units of lookahead. Node passed seven tests including mirrored bends, gap rejection and straight travel. Lua 5.1 syntax passed and installed hash matched. This checks geometry only. Live steering authority remains open.

### V6 autonomous command trial · GOG 2.51

Parked inventory resolved AIVehicleDriveToPointAutonomousCommand with minSpeed, maxSpeed and forcedStartSpeed floats. Pinned AutoDrive first true at 4.914 s and false at 17.837 s. Each of the exact type and two base queries returned no match and executing=false across 24 active and 17 inactive checks. Zero reported errors or drops. No live speed limits obtained. Keep logs local and remove after review. Next verify independent steering authority on a recorded path.

### Autonomous update result and V6 comparison

GOG 2.51 parked driving-api.txt (201361 bytes) resolved AIDriveToPointAutonomousUpdate with minSpeed and maxSpeed floats, targetPosition, minimumDistanceToTarget, driveDownTheRoadIndefinitely and clearTrafficOnPath. CreateCmd returns AIVehicleDriveToPointAutonomousCommand. Field units and live use unknown. No setter called.

Reload CET, inspect driving controls parked mounted, then capture three seconds parked, 10–15 seconds pinned AutoDrive, brake and five seconds stopped. Check Capture v6 in driving-events.txt and driving-api.txt for the specific command and readable bounds. Remove local traces after review. If unavailable, prioritize recorded-line steering feasibility.

### Autonomous update inventory · Installed, pending live report

GOG 2.51. Reload CET mods, park mounted with AutoDrive off and press inspect driving controls once. Check driving-api.txt for AIDriveToPointAutonomousUpdate and AIDrivePatrolUpdate. Compare exposed speed fields, units and setters. Record Unknown or errors separately. Delete the local report after review. Lua 5.1 mock verified report output with a missing comparison type. Installed hash matched.

### V5 stock command comparison · GOG 2.51

Mounted parked, engaged pinned AutoDrive then braked. Latest Capture v5 had first true at 4.503 s, Decelerate at 22.990 s and first false at 23.126 s with raw speed 23.37. Each of AICommand and AIVehicleCommand returned no match and executing=false for 34 engaged and 23 inactive queries. No logged errors or drops. No target was readable through these lookups. Native controller state and transient commands remain possible. Keep local traces private and remove after review.

### V5 command comparison · Installed, live trial pending

GOG 2.51. Reload CET and start pose capture parked on the motorcycle with a distant pin. Wait three seconds, engage AutoDrive for 10–15 seconds, brake to rest and wait five seconds before ending capture. Check the latest Capture v5 in driving-events.txt against drive.txt. Look for a new command type during engagement and inspect its speed fields. Both base queries include subclasses. The execution flag applies to the base query and can describe a different matching command. An empty result cannot exclude native steering. Record errors and remove local traces after review.

Lua 5.1 mock passed parked, engaged and cancelled transitions, polling throttling, one report per type and lookup errors. Installed file hash matched. Live command visibility remains unknown.

### Parked driving agent inventory result · GOG 2.51

Mounted report (199,453 bytes) resolved AIVehicleAgent and AIVehicleCommand. GetEnqueuedOrExecutingCommand and IsCommandExecuting take a CName and inheritance flag. GetInitCmd describes initialization only. AIVehicleDriveToPointCommand, AICommandEvent, AIVehicleDriveOnSplineCommand and AIVehicleStopCommand returned Unknown. No verified live speed setter. Next compare queued and executing vehicle command types before and during AutoDrive. Keep the report local and remove after review.

### Driving agent inventory · Pending

GOG 2.51 vehicle-api.txt reports GetAIComponent returning AIVehicleAgent. Reload CET, stay mounted at rest with AutoDrive off and press inspect driving controls once. Check driving-api.txt for the mounted agent, AIVehicleDriveToPointCommand fields and active command accessors. Record missing or Unknown results. Remove local inventory after review. No command creation or vehicle changes.

### V4 manual brake approaching pin · GOG 2.51

Rider tapped brake approaching a tracked pin. Last true at 44.987 s, first Decelerate at 45.004 s, first false at 45.091 s at 12.97 raw, final release at 45.130 s. Pin distance bracketed exit at 53.77 and 49.80 horizontal units. First absolute speed below 0.2 after exit at 53.576 s. Pin still tracked at 56.406 s at 15.77 units. Zero errors or drops. Exit was farther out than the automatic trial's 16–22 units. The final position demonstrates that proximity at rest alone is ambiguous. Keep logs local and clear after review.

### V4 uninterrupted arrival · GOG 2.51

Rider let pinned AutoDrive finish. Latest 812 drive rows showed engagement at 3.602 s, first false at 79.735 s at 21.55 raw speed, no Decelerate, zero reported errors and drops. Pin tracked at 22.24 horizontal units at 79.523 s and 15.55 at 79.837 s. First missing at 80.795 s, 0.25 from last observed pin. Absolute speed first below 0.2 at 82.402 s. Final distance from the last pin was 10.03 at 87.953 s. Keep traces local and remove after review. Compare with a manual cancellation close to the pin before relying on proximity.

### V4 moving brake · Pass, GOG 2.51

Pinned motorcycle, rider tapped brake before destination. Latest Capture v4 showed HoldAutodrive release at 4.520 s, mode true at 4.555 s. Last true 17.907 s at 19.978 raw. First Decelerate 17.927 s, first false 18.007 s at 19.988 raw with tracked pin 1377.60 horizontal world units away. Input briefly bounced to zero then back to full before final release at 18.027 s. Pin remained tracked through 23.637 s. No input errors, queue errors or drops. The 80 ms offset is sampled, not exact input latency. Keep logs local and remove after review. Compare an uninterrupted arrival with this logger.

### V3 parked result and V4 moving check

GOG 2.51. Decelerate rose to 1 and returned to 0 at 2.996 s with zero input errors. Raw speed reached -0.264 while parked. Map inventory exposed GetManuallyTrackedMappinID and GetMappin. V4 Lua mock passed tracked distance and missing-pin fallback. Installed hash matched. Reload CET, record a pinned AutoDrive ride and tap brake while moving far from the destination. Check pin distance, input and mode timing. Clear local traces after review. Missing pin alone cannot prove arrival.

### V3 parked input and navigation inventory · Installed

GOG 2.51, reload CET mods. Park mounted with AutoDrive off and a custom pin set. Run the driving controls hotkey. Start pose capture, wait two seconds, press and release the normal brake, wait two seconds and stop capture. Look for map methods in driving-api.txt and brake transitions in the newest Capture v3 block of driving-events.txt. Record missing hooks, inputErrors or absent actions. Delete local reports after analysis.

Lua 5.1 simulated callbacks logged brake press and release, suppressed duplicate input and excluded Jump. The mock map report survived an unavailable navigation getter. Installed file hash matched the workspace. Live player action coverage and map getters remain unverified.

### Timeline v2 · Two live rides, GOG 2.51

Rider reported early manual takeover then apparent pinned arrival on a different run. Split drive.txt on elapsed resets and match the latest two Capture v2 blocks by mode times. Both had zero logged errors and drops. Maximum drive gaps were 0.162 and 0.130 seconds. Keep raw logs local and remove after review.

| Trial | Rows | First true to first false (s) | Mounted / total callbacks | Raw speed at exit | Seconds to first absolute speed below 0.2 after exit |
| --- | --- | --- | --- | --- | --- |
| Manual | 559 | 3.442–54.269 | 1 / 11581 | 22.01 | 6.917 |
| Apparent arrival | 819 | 5.508–83.443 | 7 / 8978 | 24.60 | 3.323 |

Both had entAnimExternalEvent within 0.12 s before the first false. The second had window, audio and animation events before engagement. Neither logged a mounted destination event. Different routes and rider inputs confound braking comparisons. Next inspect independent navigation status and input around disengagement. No verified arrival classifier.

### Event timeline v2 · Installed, live validation pending

On GOG 2.51 reload all mods. Start capture while parked on the motorcycle, wait two seconds, engage pinned AutoDrive and let it finish. Wait five seconds at rest before stopping capture. Repeat on the same road with manual braking for comparison. Inspect the latest Capture v2 block in driving-events.txt alongside drive.txt. Expect mounted event names and false, true, false mode markers. Event times use the most recent update and mode is sampled about every 0.1 s. Check errors and dropped groups before interpreting absence. Remove local logs after review.

Windows Lua 5.1 mock via OBS lua51.dll passed simulated mode transitions, repeated events, other-vehicle exclusion and second capture reset. Installed init.lua matched repository SHA-256. Actual CET name conversion and event coverage remain open.

### Stock event observation result · GOG 2.51

On-foot start, mount, pinned motorcycle AutoDrive and brake. One mount and 1,775 queue callbacks, zero logged processing errors and no matching mounted vehicleDriveToPointEvent. Of 349 drive samples, 205 showed engagement from 12.228 to 34.365 s. First false after takeover at 34.471 s. Native dispatch and other receivers remain unobserved. Next inventory event type names during mode transitions to identify other candidates. Keep traces local and remove after review.

### Stock event observation · Pending

Build 2.51. Start on foot next to the bike, capture, mount, engage pinned AutoDrive, brake and stop capture. Compare driving-events.txt with drive.txt. The mounting callback checks observer activity independently. A zero queue count leaves queue visibility unverified. Even a working queue may miss native dispatch. Record CET errors and remove the local event file after review. Reload the previous logger to remove observers.

### Driving inventory result · GOG 2.51

The parked hotkey produced 171,538 bytes in driving-api.txt. vehicleDriveToPointEvent exposes targetPos (Vector3), useTraffic (Bool) and speedInTraffic (Float). vehicleAutoDriveSystem and AIVehicleDriveToCommand resolved as Unknown. No confirmed live target setter or arrival callback. Next observe whether the event fires during stock pinned AutoDrive and compare its fields with the drive trace. No commands issued. Keep the report local and remove after review.

### Driving controls inventory · Pending

GOG 2.51 with CET. Reload the mod and bind CyberCycle: inspect driving controls. Press once in free roam with overlay closed while parked. Inspect driving-api.txt for speed, route and cancellation methods. Candidate type names are speculative. Record unavailable types separately. Remove the local report after analysis. This invokes no vehicle commands.

### Pinned arrival without rider braking · GOG 2.51

Rider let stock AutoDrive finish. Latest elapsed-time block had 578 paired poses and drive readings. Mode was true at 4.387–55.275 s. Bend minima were 10.36 and 10.18 raw, peak 25.06 at 31.018 s. First false at 55.381 s with speed 22.16. Absolute speed first below 0.2 at 58.628 s after 37.16 world units. Last 20 samples displaced 0.22 units net. Arrival was reported by rider, with no destination event logged. Keep files local. Next distinguish destination completion from manual cancellation.

### Badlands HUD clarification

Rider confirmed 65 mph at cruise. The final 22.092 raw reading would imply about 2.94 displayed mph per raw unit if simultaneous. No synchronized HUD timestamp exists. Check another cruising speed before adopting any conversion.

### Stock AutoDrive telemetry · GOG 2.51

Reload CET logger, start parked, engage pinned AutoDrive and brake. Split drive.txt and captures.txt on elapsed time resets. City trial had 223 rows and a negative speed transient before deactivation. Badlands trial had 302 matched rows. Mode read true from 7.171 through 24.631 s and false at 24.740 s. Peak raw speed 25.061, final engaged speed 22.092. Median 3D displacement per update second divided by raw speed was 1.00035 from 14–24 s. After cancellation the first absolute speed below 0.1 occurred at 28.945 s, 37.05 world units later. Rider saw 65, units unknown. No brake input timestamp or verified road speed limit. Keep traces local and remove after review.

### Mounted inspection retry · Pass

Build 2.51 exported 78,298 bytes of vehicle type information while parked. Found IsAutoDriveModeEnabled and GetCurrentSpeed, plus timed brake methods. No direct target speed setter identified on this type. Next record drive.txt (elapsed seconds, mode flag, raw speed) during a pinned ride and brake takeover. Compare against pose displacement and HUD before assigning units. Remove the local files after analysis.

### Mounted API inspection · Pending

Starting capture on foot and mounting later produced pose rows through 16.717 seconds but no report. The first implementation checked only at toggle time. Retry with inspection on the first mounted sample, including when recording begins on foot.

GOG executable product version 2.51. Start pose capture already mounted and stationary with overlay closed. Stop after five seconds. Inspect vehicle-api.txt for speed or AutoDrive methods. Missing symbols are inconclusive because the controller may live elsewhere. If inspection fails, record console error. Remove the local report after analysis.

### Stock motorcycle AutoDrive · Rider observation

GOG PC with CET. Set a map pin beyond two bends and engage AutoDrive. Rider reported both bends completed hands-free. Separately pressing either accelerator or brake disengaged automation. Ordinary throttle cannot supply effort while retaining stock steering in this setup. Exact build, model and speeds were not recorded. No additional mod to remove. Next inspect speed control independently of rider inputs.

### Mounted pose and in-session export · Pass

GOG CET CyberCyclePose, manual winding hill ride with lane deviations. Expected mount, changing position and forward vector, then dismount. Read captures.txt while running. Of 730 rows, 275 were unmounted and 455 consecutive mounted poses spanned 3.272–52.207 update seconds. Maximum mounted interval was 0.141 s. Summed 3D displacement was 601.92 world units and Z ranged from 139.44 to 161.73. Forward vector lengths stayed within 0.000007 of unity. Use for geometry tests only. No lane boundaries or control authority established. Keep the raw trace local.

### CET on-foot capture

GOG with CET, overlay closed during hotkey presses. After exit the mod log contained 21 unmounted samples over 2.236 update seconds bracketed by both toggles. Mounted pose remains unverified. The revised logger appends a block to captures.txt in the mod folder on stop or after 300 update seconds. Check the saved count in the console before reloading. A new block starts when elapsed time resets. Delete the local capture file after review. In-session export still needs live verification.

### Wake after idle shutdown · Pass

With QZ still open, the rider resumed hand pedaling. The same subscription changed from zero at 15:21:22 UTC to 31 rpm and 19 W at 15:21:26 UTC, then 33 rpm and 20 W at 15:21:37 UTC. No client reconnect was required. Actual time from first pedal stroke to receipt is unknown.

### Merach idle shutdown · QZ iOS 2.21.6

Leave the self-powered bike idle with QZ open and observe DirCon 0x2AD2. The rider reported shutdown before 15:20:23 UTC on 2026-12-29. Through 15:20:36 UTC, notifications continued at about 1 Hz with zero speed, cadence and power, indistinguishable from the preceding stationary samples. The decoder does not expose a bike-link flag. This checks idle shutdown only. Loss during positive effort remains untested. The local observer closes after 15 minutes.

### Merach via iPhone QZ 2.21.6 · Partial pass

Run `node experiments/dircon.mjs HOST 36866` with the phone LAN address replacing HOST. Expect 30 seconds of receipt times and indoor bike values. The socket closes automatically. No resistance commands or saved files. Use `node --test tests/*.test.mjs` for regression checks.

Hand pedaling yielded 24 rpm and 13 W rising to 48 rpm and 30 W. After stopping, cadence and watts reached zero as speed declined from 6.17 to 5.46 km/h. A second run returned 30 samples in 30 seconds. Four offline tests passed. Only the observed 0x0264 layout is supported. No calibration, power provenance or bike disconnect conclusion. Repeat with normal pedaling and compare QZ display before testing bike loss.

GOG CET scripting log confirmed mod load and hotkey registration. The first print-only trial left an empty mod log. Retry with explicit spdlog output. iPhone QZ 2.21.6 did not connect on candidate port 6666. Server settings remain unknown.

Neither application was detected running during setup. The default Steam library did not list Cyberpunk. For each run record versions, exact setup, expected versus observed transitions, failure details and cleanup here. Pose access, automatic steering, braking, S29 signal validity and loss handling are untested.


[First-right steering review](../docs/NATIVE_STEERING.md) · Retain analog steering. V33 completion is rider-session history. The available local trace ends early. Offline replay completed with 1.075 m peak error. Native point commands leave junction travel to game AI.


### QZ power to speed

Python 3.14 offline, no game, controller or trainer required. Run python -B -m unittest discover -s tests -p "*_test.py" from repo root. 27 passed including power launch, stale/missing release, zero watts with wheel speed, climb, downhill coast and flat decay. ViGEm denied bus access on import, so game_window now imports the driver locally and mocked window tests exclude it. Updated the old focus test to pass an explicit stick value and assert neutral on release. No live setup to remove.

experiments/route_trial.py QZBridge.sample -> follow.live_drive -> SpeedController.step uses experiments/cycling.py CyclingModel.step. Assume 90.7 kg rider plus 11 kg bike, CdA 0.37 m², rolling coefficient 0.004, air density 1.225 kg/m³ and 97% efficiency. Bounded launch force, 50 ms substeps, 250 ms maximum elapsed update. Flat 300 s at 165/170/190/200 W gives 18.45/18.66/19.48/19.86 mph. These are modeled targets. Trace columns four and six are actual and target m/s. Grade uses existing 8 m elevation preview once moving, flat at launch. No grade transmission.

Future 6th Street check after approval: start flat, put the rise and descent within 225 m, pedal steadily then coast over the crest. Compare actual and target through both slopes. Avoid a full stop mid-section because the existing low-speed guard ends the trial. QZ freshness measures message age only. No new route or live ride tested.

### Full loop recording and trial

Supersedes V15 section limits. Installed V17 capture alone stops at five minutes. In the repo game-mod/CyberCyclePose/init.lua allows 35 minutes capture and 30 minutes from route toggle. Updating the installed copy requires separate approval. Current Python helper allows five minutes to start, then 30 minutes. Shadow and live follow the entire loaded route once unless --first is supplied. Manual finish near the last 3 m, no automatic parking.

With the helper off and AutoDrive off, toggle CyberCycle: toggle pose capture while mounted, ride continuously, stop and toggle capture off. Copy captures.txt immediately before another capture overwrites it. Run node experiments/route.mjs local-data/6th-street-poses.txt local-data/6th-street.json with a fresh filename. Check horizontalLength and saved sample count. A gap over 0.5 s or 10 units invalidates the trace. Keep private files local. Verify full route selection using the mocked follow test in tests/route_trial_test.py. No CET session exercised.

### Mid-loop pause

Repository logger and persistent DirCon helper must be updated together. Start a capture and route normally. Toggle recorded route trial off before a break, brake and remain on the same motorcycle. Keep capture on. Toggle the route again while aligned at the parked location, then pedal. Capture still expires after 35 minutes total. Each resumed segment gets a new trial clock. Ending capture clears resume eligibility. No checkpoint across helper restarts.

CET endRoute writes stop and retains the vehicle for a toggle, rider override or mid-route low speed. publishRoute marks resumed poses. run_trial retains progress in memory, follow resets speed and steering history and validates position before launch. Local projection accepts up to 0.75 m behind or 4 m ahead with the existing start alignment, height and lateral checks. A rejected resume ends assistance. 32 Python tests passed offline with mocked input including parked resume, wrong heading, missing checkpoint and continuous progress. No CET reload or game input. Roll back the installed logger from its backup and restart the matching prior helper if necessary.

### 6th Street live loop · QZ after low-speed fix

GOG 2.51, CET, full 456 m course, resumed at 13.26 m. Helper reached End of steering section at 452.45 m after 1,659 decisions. Rider reported completing the loop, good turns, slow climb and faster descent. Over 50–100 m mean actual/target was 4.02/4.30 mph and over 215–320 m 21.94/21.85 mph. Roughly 193 W during the former using sample order, without synchronized watt timestamps. Verify the grade and power calibration before changing speed gains. Resistance off. Private traces excluded. No repeat needed for this observation.

### 6th Street · scaled grade live finish

Full-loop end reached at 452.51 m. All 21 DirCon writes including reset returned status 0. Requests ranged 3–10 vs 1–12 previously. Rider confirmed better feel and turns. At 330–359.76 m mean speed fell from 23.6 to 21.1 mph and peak absolute assisted offset from 1.425 (clipped) to 0.729 m. Previous guard exit at 359.76 m. Changes to speed and release coincided. For a small easing, set uphill levels per effective percent to 0.61 from 0.65. Offline recorded grade peak 7.325% maps to 9. Keep 60% grade scale, flat 5 and descent 0.50.

### 6th Street sign-off and next loop

**Milestone 1 complete by rider sign-off.** The rider confirmed both recent 6th Street finishes were hands-free and accepted the three-ride requirement. The earlier completion resumed at 13.26 m. No additional 6th Street repeat required.

**Baseline to keep.** Full 456 m course, 457 points. Latest ride reached the finish at 452.50 m with 1,291 decisions and 0.6055 m peak assisted offset vs 0.729 m previously. Both cleared the last left near 360 m. Rider liked the final feel. Keep earlier stick release and the existing guard. Local 6th-gentle-012800 log shows levels 3-9 and acknowledged flat reset to 5. Helper shut down after ride.

Use experiments/route_trial.py with QZ DirCon, 60% grade for speed and load, flat 5, uphill 0.61 and downhill 0.47 levels per adjusted grade point, outgoing range 1-12, 0.5 point deadband and 1 s interval. Launch divisor floor 0.4 m/s, drive cap 450 N. Keep --enable-resistance explicit. Use the full course without --first.

**Original hill recording brief (completed).** Start on a flat straight. Aim for 1-2 km with a sustained 6-9% recorded climb (3.6-5.4% effective), linked lefts and rights and a comparable descent with room to coast before a bend. Leave helper and AutoDrive off. Toggle pose capture on while mounted, ride continuously, stop and toggle capture off. Copy captures.txt before another capture overwrites it. Use fresh names with node experiments/route.mjs local-data/hill-loop-01-poses.txt local-data/hill-loop-01.json. Check gaps, elevation profile, closure and full path. Keep private files out of Git.

For the first comparison verify the game PID, installed logger and fresh QZ. Compare steady uphill watts and actual vs target speed, resistance transitions, zero-watt coasting and corner exit error. Separately verify physical unload on stale data and disconnect plus manual rearm before closing Milestone 2. Desktop start/stop, FIT save and optional Tudo export follow.

### First hill comparison · 2026-12-30

GOG Cyberpunk2077 PID 5044, matching CET logger, QZ DirCon, signed-off 60% and 5/0.61/0.47 profile. Expected one full 2475 m pass. Rider reports traffic impact on descent and keyboard finish after failed retoggles. Last assisted progress 1723.31 m, 7358 decisions. Private hill-loop-01-20261230-120324 replay contains 770 QZ samples including retries. Filter route-results to the last Lost reference line trial and average by decision at 615–915 m: 225 W, target 2.15 vs actual 1.70 game units/s. Reset reply 81 status 0. Helper stopped. Keep automatic disconnect recovery open. Test ambient traffic off/on at the same location before another physical climb.

### Hill resistance ceiling

2026-12-30 · First hill log seq 20 requested 12. Peak adjusted grade 13.769%. Offline 5 + 0.61 times adjusted grade rounds to 13 on 926 of 7358 decisions above the old ceiling. QZBridge opt-in raises only the upper clamp. Python unittest discovery route_trial_test.py passed 32 tests including 4001 grade comparisons. No device writes. Rider reports two cars disappeared after enabling Ghost Mode and no further traffic in sight.

### Ghost Mode hill pass and downhill limit

2026-12-30 · PID 43596, QZ iOS 2.21.6 DirCon, Ghost Mode ON, full hill baseline. Guardrail exit 1888.4 m at 19.60 m/s. Last 7860 rows of private 124122 route results: multiply tspeed by 2.237. Peak 48.16 mph. Absolute side over 1 m in 40/167 decisions above 40 mph vs 0/250 at 30–40. Flat reset seq 87 status 0, helper stopped. Next compare same descent with target limited to 13.4112 m/s and zero throttle at or above it. CET brake override prevents active braking. All 33 route trial tests passed offline. Check actual overshoot and corner exit before tuning steering.

### Parked hill rejoin

With --rejoin, start a fresh capture while stationary, aligned on the recorded lane near 1500 m. Toggle route once. For loss stop capture, park on a distinct straight away from crossings, start fresh capture and toggle again. Same-capture pause still requires the checkpoint. Keep private results and end capture when stopped.

Offline Python 3.14 simulate(points[1500:], speed, offset) on hill-loop-01 with gain 0.38, offsets -0.5/0/0.5: 13.4112 m/s exited near 2073 m, 20 near 2077 m. Parked projection at 1500 succeeded. 34 trial tests passed. No live test. Compare actual speed and lateral error through 1888 and 2073 before changing steering.

### Parked alignment feedback

2026-12-30 · First two parked hill retries returned Lost reference line. Offline projection on the private course accepts the first 1.55 m offset at 1039.47 m and advises right 2.0 m and right 13 degrees on the second. Fresh --rejoin allows 1.85 m and 10 degrees. Guidance searches 12 m within 1.5 m elevation and ends the attempt before drive. Stop capture and start fresh after repositioning. 35 route tests passed. Verify CET feedback live.

### Ghost downhill rejoin and resistance

2026-12-30 · PID 43596, CET, QZ iPhone 2.21.6. Rider confirmed parked hint then successful alignment. Private 130102 log: rejected pose then 1039.8 m start, lost at 2078 m after 1655 decisions, last speed 11.18 m/s. Rider observed Merach 1 throughout. No DirCon sends or reset. Parked rejection previously disarmed the bridge. Preserve explicit arming only for clean parked projection failures. Live faults still latch. Helper stopped.

Offline simulate(points[1500:], speed, offset), gain 0.38, offsets -0.5/0/0.5. Extra recovery alone failed near 2084–2086 at 13.41 m/s. Earlier preview plus faster stick slew and bounded recovery reached 2472 at 11.18 and 13.41 for all offsets. At 15.65 all exited near 2258. 37 route tests passed. Verify physical levels after a rejected alignment and compare corner exits live.

### Roundabout reversal

2026-12-30 · Ghost Mode, QZ 2.21.6, saved 130912 controller, 1515.9 m parked start. Expected finish. Lost reference at 2253 m (5.85 m/s). QZ acknowledged reset 27. Helper stopped. Pose 82.606 at 21.6 degrees lag and 1.74 m offset failed old projection and passed revised projection with progress initialized at 2253 and speed from last accepted decision. Recorded heading dropped to 55 degrees while path turned from 58 to 88. At up to 8 m/s allow 30 degrees only for same-direction lag on bends of at least 15 degrees across 6 m. Retain 0.8 s timeout and 1.9 m low-speed guard. Increase stick slew with curvature, tapering to existing fast settings by 11 m/s.

Python offline simulate(points[2210:], speed, offset) on hill-loop-01 at 5.85, 6, 7, 8, 9, 10, 11.18 and 13.41 m/s and offsets -0.5/0/0.5 reached 2472 m in 24/24 vs 15/24 previously. At 5.85 centered, first positive stick after 2245 moved from 2250.14 to 2248.89 m. Approximate model previously passed 5.85 despite live loss. 43 Python tests passed. Verify in game from straight before roundabout.

### Switchbacks 01 · offline baseline

2026-12-30 · CET pose capture, Node 22.23.2, Python 3.14. Expected continuous downhill. Private switchbacks-01-poses.txt includes prior rides so split on last nonincreasing timestamp before running node experiments/route.mjs local-data/switchbacks-01-session.txt local-data/switchbacks-01.json with unused output. Earlier unmounted gap at 458.449 s belongs to old data. Latest 969 poses, 1057.71 horizontal metres, max interval 0.131 s and max step 1.94 m. 1058 points accepted by load_route. Drop 123.65 m. Peak 8 m grade -23.83% at 746. Main bend peaks at 354/506/745/945 m. Additional tight turn at 1031 m on flat.

Offline simulate(path, speed, offset) and reversed path, default gain, offsets -0.5/0/0.5. All offsets finished both ways at 5 and 8 m/s. At 11 and 13.4112 m/s all timed out in recovery near original 1031–1032 downhill or 42–44 m into reverse. Test final bend separately. No game input or QZ writes. Helper off. Preserve original reference to compare future lane smoothing.

### Switchbacks downhill · brake and bend preview

2026-12-30 · PID 43596, CET, Ghost Mode, iPhone QZ 2.21.6. Private 133623 run cleared main turns near 354/506/745/945 at 28.8/28.9/29.1/29.6 mph. Expected finish. Lost at 1030.98 m, 11.77 m/s, steering saturated. Flat reset seq 30 acknowledged, helper stopped, original CET backed up privately. Rider reports banking on switchbacks and flat final left. No roll measurement. Input log shows Decelerate press/release. Replace prior route brake cancellation with throttle suppression. Keep handbrake, steering and AutoDrive takeover. Reload CET before using updated Python.

Offline corner_limits on switchbacks-01 leaves all four centers at 30 mph. At 995/1015/1031 m target ceiling is 26.5/20.8/17 mph. simulate(path[980:], speed, 0) ends at 7.6 m/s and times out in recovery at 11.77. Constant-speed simulation cannot predict game brake response. 45 Python and 8 Node tests passed. Lua 5.1 syntax and mocked actions passed. Next verify rider brake and release on straight then actual turn-in speed, overshoot and line hold.

### Switchbacks finish and moving retry

2026-12-30 · GOG CET, Ghost Mode, QZ 2.21.6. Private 134557 trial completed at 1053.72 m, 1697 decisions. Last turn near 1031 m improved from 26.3 to 19.8 mph, 1045 m at 16.9. Rider accepted turns. Rider reported missing reset. Alignment hint then Park before rejoining disarmed writes before 9 m rejoin. Zero DirCon sends, 186 QZ samples preserved. Helper 41712 stopped. Treat moving preflight as parked refusal only before starting with clean bridge. Mocked retry through finish requests 1 then 5. 46 Python tests passed. Verify physical load and reset next ride.

### Gentle switchbacks comparison

2026-12-30 · Python 3.14 offline, helper off. See [comparison command](../docs/ROUTE_BUILDER.md#gentle-smoothing--offline-comparison). Goal: reduce heading fluctuations without widening the 17 mph bottom target. Maximum shift 6.45 cm at index 32. Total absolute change in successive heading increments fell from 161.87 to 92.42 degrees. At 17 and 20 mph both paths finished all three offsets in both directions. At 25 and 30 mph both lost the bottom turn at every offset. Fixed-speed steering simulation excludes braking. Traffic flags never changed from false in the two saved descent event histories. No lane clearance established. Both private copies retained. 48 Python tests passed.

### Simulated HUD preview

GOG CET 1.40 target, Lupa 2.9 Lua 5.1 mocked ImGui at 1920x1080. Expected and observed armed then off at 199 W, stale without watts, hidden then armed. Installed SHA256 matches source. Rider subsequently accepted the simulated layout. Check final left 20 versus target 17 and minimap clearance. If drawing fails inspect CET log for CyberCycle simulated HUD error. Exit and remove only mods/CyberCycleHUD to clean up.

### Live climb HUD

Combined test: GOG CET, Python 3.14, QZ DirCon. Rider accepted simulated layout. 1204 poses, 1260.43 m, gentle max shift 0.088 m. Parallel observer reported 23 RPM and 14 W. Lua 5.1 mock cleared watts and RPM after 0.8 s frozen sequence. Expected live cadence and uphill grade. Rider results follow. Exit observer after helper, remove ride.txt when stopped.
Climb 1419 accepted in game. Rider confirmed deliberate stop and restart. 166.643 s at 340.12 m to 237.421 s at 340.30 m. 1256.68 m finish, peak error 0.50 m, 8184 decisions. Reset request 5 acknowledged. Offline replay with stationary zeros: 189 W average, 215 W NP, 104 kcal estimated, 441 ft route gain vs 442 ft captured. Solid digits installed after this ride.
Climb short retry, same gentle line and controls. Parked pitch -1.13 deg. Rider accepted launch and readings. Manual telemetry stop at 234.61 m after 1406 decisions, peak error 0.488 m. Level 5 reset reply seq 18 status 0. HUD final 204 W average, 16 estimated kcal, 74 ft, 79 seconds, NP missing. Offline route-results replay 203 W average and 241 W NP. See replay below.

### Normalized power replay

Offline replay: 1406 short climb decisions with position absent at index 100 modulo 170. Original reset yielded blank NP. WorkoutFeed and clean replay both yielded 241 W NP, 203 W average. Lua 5.1 mocked drawing reported NP W 241 then NP W -- after 0.8 s frozen. Original transient reads were not logged. 53 tests passed. Observer restarted parked, live NP pending.
Rider verified CyberCycle: toggle live HUD in game. Hide and restore passed.
FIT pilot: Python 3.14 Garmin FIT SDK 21.225.0 and fitdecode 0.11.0. Expected GPS-free import. Short climb decision replay 83 records, 233.41 m, 82 s, 22 m ascent. Tudo offline processRideFile accepted all samples. Mocked Lua 5.1 completion prompt and save click passed. Gap test preserved 4 timer seconds in 13 elapsed. 55 tests passed. In-game save and Tudo persistence pending. Keep journals private and remove the optional recorder when finished.

### Night City short climb replay

Local capture, one-second nearest pose, virtual FIT and independent CRC readback. Tudo file processing and route extraction returned one 83-sample line with zero coordinate difference. Four zoom-18 tiles showed the correct U-turn and exit. Maximum sampled distance to nearest white street-fill pixel about 4.4 m on the approach. This is a visual check, not lane guidance. No coordinate correction applied. Offline HTML default dark filter tested in Chrome. Keep FIT, map preview and captures private. Signed-in rendering pending.

## Parked FIT import pilot
Python 3.14, Garmin SDK 21.225.0, fitdecode 0.11.0. Run unittest discover
separately for ride_fit_test.py and ride_history_test.py with -B and the FIT
dependencies. Expect local-only save, preserved originals, interrupted recovery
and remembered receipts. Offline targeted checks passed. Mock Lua exercised
confirmation. Firebase emulators retained one original under concurrent retries.
Early CET finish and hosted upload passed on Climb 1419. See docs/RIDE_TELEMETRY.md for sample counts. Stop the history worker with Ctrl+C.


### HUD telemetry gaps

Python 3.14 and mocked Lua 5.1 via Lupa. Replay a 1260 m course at 3 m with a 2.1 percent grade. Drop the route fields for 100, 350 and 500 ms cumulative. Expected and observed: checkpoint 4/1261 visible for the first two, cleared on the third. Missing power warned immediately. Resistance off cleared cached progress and a stalled sequence hid the route. In-memory only. Live review pending.

## Capture totals

2026-12-31 · Windows Python 3.14.0 and local OBS lua51.dll, offline. Compiled CyberCyclePose/init.lua and replayed its accumulator with 0.1 s CCPose rows, heading (1,0,0). Compare each valid prefix from 12 m against _capture_points and _distance_path. Feed save_capture and save_route through process_ui_request in a temporary directory and independently sum loaded JSON XY chords and positive Z steps. Expect exact copy and matching displayed precision.

Straight x=0..80, y=0, z=0.2 times max(0,min(x-10,30,70-x)), repeat x=20 fifteen times then unmounted and no-player. Flat, climb, pause and descent passed at 80.00 m and +5.82 m. Reset and append a second trace (20 cos(i/20),20 sin(i/20),-0.02i), i=0..122 rounded to four decimals. Zero reset passed, 121.99 m +0.00 became closed 120.64 m +0.00. Both raw copies matched bytewise and both JSON summaries matched. A late pose triggered Trace gap. Temporary exports cleaned up. CET rendering and physical idle jitter pending.

## Capture HUD

Python 3.14.0, OBS Lua 5.1, mocked CET callbacks, GetMod and ImGui, temporary directory cleaned after replay. Expected and observed no card at idle, zero on start, hill 0.05 mi +19 ft matching process_ui_request, visible after rejected trial, hidden on accepted trial and pause, reset on next capture, frozen gap warning and hidden on stop. Verify actual CET lookup, placement and text fit in game.

## Capture-only launcher

Local Windows launcher with Python 3.14. Mock clicks returned capture, ride and cancel. In-game capture-only user test confirmed save, library availability and lap switch feedback. Stop capture helper with Ctrl+C. Full ride from picker pending.

## Parked route selector

2026-12-31 · Installed Codeware scripts and REDscript 1.0.6 compiled the native popup in an isolated cache without warnings or errors. Python 3.14 with a Lua 5.1 mocked game and real helper replayed six private exports. Expected and observed a blocked moving open, controller command navigation, linked start and finish, confirmation, capture-only validation, parked ride route change, movement exit and helper timeout. Commands were injected with mock widgets. No game input, ride controller or bike connection required. Use temporary request and reply files and remove them after testing. Rider later confirmed the selector worked in game. Check input leakage separately. Confirm the selected route with a parked helper and check that the trial stays off. Roll back the selector by restoring the prior CET Pose and HUD files and removing only the CyberCycleRoutes.reds file before the next launch.

## Parked switch and first steering row

2026-12-31 · Windows full ride 12:13. User confirmed the parked selector works. The helper reported Route switched, then Resistance disarmed before rejoin. In the last five captures four steering sessions ended with a Target speed label after 3, 1, 4 and 1 decisions. The other needed a 0.5 m left correction and 15 degree turn. CET matched the middle of Resistance OFF as a terminal status. Python 3.14 mocked parked selection during the idle follower switched paths, retained prior clean arming and sent zero load packets. Dirty switch, live switch and fault latch tests passed. Lua 5.1 replay of the pose publisher kept the normal warning active and returned actual steering and preview stop reasons including alignment details. 73 Python tests passed. Temporary files removed. No hardware or game control exercised. Reload CET while parked and restart the helper before the next live check. Verify actual load and reset separately.

## Simulator guidance row

2026-12-31. Windows Lua 5.1 with simulated CET callbacks and ImGui labels, files in memory. Run the two mod scripts with an idle telemetry feed. Expect capture start and stop, helper wait, current live steering, resistance warning, then persistent stop details. Mock a 0.5 m lateral adjustment and a 15 degree heading change. Actual alignment text stayed present after six seconds, a three-part hint wrapped, and hiding the HUD restored warning delivery. Confirmed 166, 208 and 232 design units for idle, one and two rows at scales 1, 1.5 and 2.5. All 73 Python tests passed. No game session or device started. The rider subsequently confirmed the integrated display worked in game.

## Parked selector and HUD rider review

Windows, CET with the native selector and integrated guidance installed. The rider confirmed the selector worked and subsequently confirmed the guidance update was readable in game. Resistance still showed OFF. A helper restart is the current way to request arming again. The report does not establish the first fault or the physical load. Leave recovery open under [Milestone 2](../docs/ROADMAP.md). No new device session was started for this documentation pass.

## Route start travel and waypoint

Rider-reported tests on Windows with CET and an owned motorcycle. The nearby mounted move passed with the camera following and the requested heading. After distant recall the vehicle record matched but the entity changed. After remount the heading was about 170° from the target. The rider reported that the fallback waypoint command worked in CET but no marker appeared on the minimap. End-to-end travel and visible guidance remain unverified. Follow-up probe versions and cleanup were not recorded.

### Full ride picker after restart

Python 3.14.0 on Windows. Run python -B -m unittest discover -s tests -p ride_launcher_test.py. Mock dialogs and game discovery. Expected and observed the legacy fallback and exact selected path with duplicate filenames. Temporary files auto-clean. Native dialog and live startup remain unverified.

## Parked ride saving and restart recovery

Python 3.14 on Windows, temporary journals, mocked transfers and simulated busy files. Run python -B -m unittest discover -s tests -p "ride_*test.py". Expect verified local output even with a locked panel or History, recovery of the last result, and no automatic resend. Passed offline. A temporary Lua popup simulation covered completion, cancellation, naming and history. Temporary fixtures clean up on exit. Parked controller input, focus and layout need game verification.

## Keyboard ride names

Offline naming check on Windows with Lua 5.1 and REDscript 1.0.6. Compile the route input with Codeware in a temporary cache and mock popup commands against a temporary folder. Expected and observed ordered text, undo on Esc, controller edits and no save until separate confirmation. Remove temporary files. Physical keyboard focus and game shortcuts need a parked check.

## Full ride and Save Ride follow-up

Windows, Python 3.14. Run python -B -m unittest discover -s tests -p "ride_*test.py" with temporary journals, mocked uploads and a mocked desktop picker. The picker should preselect 6th Street even with other exports. The recorder should restore local results without resending. Both passed. Temporary folders clean up on exit. The rider confirmed Save Ride, History and a short transfer in game. Keyboard input, automatic completion and restart display remain parked checks.

### Bottom HUD replay

On db15983 with local HUD edits, use Python -B and OBS Lua 5.1 with mocked CET callbacks, ImGui, process wait, clock and QZ bridge. Feed a temporary three-point route, active Steering lap status and 200 W at one-second intervals through climb_hud.mirror. Read each ride.txt sequence via HUD onUpdate and onDraw. Expected and observed NP W -- at elapsed 29 and 200 at 30. One stale power sample retained 200. A Parked rejoin at log entry reset NP to -- through 29 seconds and restored 200 at 30. A frozen sequence blanked after 0.7 seconds. Existing feed tests cover stops, missing watts and brief pose gaps.

Mock Pose returned RES OFF and bend cues without line offset, restored offset on toggle and showed ALIGN BIKE while disabled. At 1920×1080, 3440×1440 and 5120×1440 the ride rectangle stayed centered and inside the screen. In 1481×704 design units it spans x 360.5–1120.5 or has more side clearance on wider screens. Side panels end at x 176 and begin at width minus 190. Check actual font widths, native overlays and wrapped cues in CET. Temporary fixture files were discarded.

### Left column replay

Repeated the bottom HUD mock with capture totals enabled at 2548x1423, 1920x1080, 3440x1440 and 5120x1440. All five panels occupied the expected left edge positions (0, 148, 308, 338, 429 scaled units). Capture ends at 484. The centered ride panel starts at or beyond x 360.5, clear of the 190-wide column. Verify native game icons while parked.

### Live HUD check

The rider accepted the bottom panel and confirmed the left Route stack after reloading CET with the updated HUD and Pose. The previous right panel covered objective text. Live NP timing, gap recovery and the alignment hotkey were not individually reported.

### Parked route save

Python -B unittest discovery with route*test.py passed 54 tests in a temporary source copy. Synthetic captures covered missing data, invalid names, active trial refusal, capture-only and full mode, duplicate protection and preserving the loaded path. Mock Lua 5.1 picker commands covered empty library, keyboard case, space conversion, deletion, cancel, review, save reply, refresh and controller entry. Discard temporary requests and exports. Verify F7 focus and route preview in game after updating Pose and restarting the helper.

The rider confirmed keyboard naming and saving but reported a stale list. Mock Lua 5.1 save replies now trigger browse in capture and ride modes. Synthetic previews selected the second of two routes and the only route respectively without issuing select. See the subsequent live check below.

### Live F7 save and refresh

With the updated Pose picker installed, keyboard entry worked. The helper replied Invalid selector request before restart. After restarting it, a capture failed validation with Gap or tight reversal near 228. A subsequent save succeeded. The active library grew from two valid routes to three, the selector returned capture 3 and the rider confirmed the new preview looked good. This verifies Capture Only save and automatic refresh. Full Ride refresh and controller naming remain live checks. Private captures and JSON stay local.

## Recorded seam replay

Base db4e7a5, Windows Python 3.14.0. The rider confirmed lap-switch feedback and separately reported loss of the reference near the finish. A synthetic 5 m/s rejoin hit Park before rejoining under the prior relaxed path. The original helper could increment on End of steering section, Lost reference line or Route progress discontinuity. No rider trace established which occurred.

Run python -B -m unittest discover -s tests -p "route*test.py" from a writable source copy. The initial sandbox run passed 53 of 54 with a synthetic export failure. Isolation alone passed 54 of 54 in the copy. The final suite passed 66 route tests and 95 overall with "*test.py". Expected and observed one lap per outbound crossing through three full synthetic circuits with continued steering. A mocked resume crossed into lap three then a large jump stopped with Lost reference line. The mock bridge stayed disarmed after a parked rejection. Replays cover variable spacing, seam bend, crossing, wrong deck, near reversal, pose gaps and seam jitter. Tests use generated paths, temporary files and mocked inputs. No game or trainer involved. Discard temporary source copies after comparison. Live tracking, CET display, physical load and the saved ride across a real seam remain unverified.

Second loop check · Python 3.14 offline. CET acknowledged ON at 11:27:24, mode was rewritten OFF at 11:29:35, selector succeeded at 11:29:53. Steering ended at 34.8904 s. Replay the last monotonic capture block with XY-derived speed above 0.5 m/s. Single-pass reproduced the finish at 34.890 s. Forced loop projection reached lap two plus about 4 m on the same poses. Post-release motion was unassisted. Expect parked ON to survive an open default and return only on the matching loop. Run route_loop_test.py with unittest discovery. Temporary mode files self-clean. Live retry pending.

## Live loop replay confirmation

2027-01-01 � rider reported multiple laps after helper restart, parked selection and confirmed ON. Expected continued steering beyond three crossings. Observed four crossings and lap five before Rider ended telemetry. Read the last Trial block in route-results.txt and group rows within 3 m of each multiple of cumulative XY lap length. All 1,645 rows advanced, with steering on both sides and peak absolute lateral error 0.50 m within these windows. Local FIT session and 96 journal rows agreed at 537.66 m in one segment. History marks the interrupted fifth lap partial. No physical resistance conclusion. Read-only Python offline check with fitdecode CRC validation. Leave local records private. No cleanup needed.

## Parked F7 lap choice

Python -B unittest discover -s tests -p "*test.py" passed 97 tests in the temporary source copy. Use a synthetic closed circle, an open course and a temporary selector directory. Expected and observed OFF, repeat confirmation, ON on refresh and single-pass confirmation. Active, capture-only and open requests rejected. In OBS Lua 5.1 compile selector.lua and replace the final return in memory with a mock request collector. Decode two sample fields and optional laps=off or laps=on. Accept, right, back sent nothing. Accept, left, accept sent repeat. Starting ON and choosing right sent once. Plain rows sent select. Temporary files self-clean. In-game layout and cross-panel acknowledgement pending.

## Opt-in steering display

Rider confirmed the parked selector ON choice through one and a half laps and reported a persistent steering/lap row. Use OBS Lua 5.1 offline with synthetic active lap 3, fake GetMod, hotkey callbacks and label collector. Expect and observed LAP 3 at x=112 in Workout with routine guidance hidden. Toggle twice for visible steering and hidden again. Resistance OFF, waiting prompt and manual stop remained available. In-memory mocks require no cleanup.

**Live verification passed.** After reloading the updated CyberCyclePose and CyberCycleHUD mods, the rider confirmed that the lap count looked good in the top-left workout panel and the alignment hotkey showed and hid steering details.

### Launcher and loop ride

2027-01-01 - GOG 2.51, CET 1.40.0, Night City Ghost Mode 0.1.16 BETA and Disable Car Chases random YAML. Expected direct QZ confirmation with the default route and parked replacement in F7. Rider saw Peaceful Rides On, reached QZ without a picker, switched to a test loop in game and rode several successful laps. No startup failure reported. The earlier QZ cause remains unknown. Offline launcher tests covered temporary mod files, running-game refusal and rollback. Live Off/On changes and pursuit suppression remain unverified. For normal play apply Off before starting the game. Keep test routes and ride files private.

## Sustained recording
Windows, Python with garmin-fit-sdk, synthetic 10,801 ticks. Run python -B -m unittest discover -s tests -p ride_recovery_test.py. Expected and observed one three-hour activity with one paused second, 1080 kJ and an unchanged damaged journal. Temporary directory cleans up automatically. Disk failure during append can leave an incomplete block. CET runtime and physical steering untested.

## Gearing priority and long ride installation

Windows, Python 3.14 and OBS Lua 5.1. Game closed. Backed up installed pose privately, copied repository init.lua and matched SHA-256. Compiled installed source. Replayed capture accumulator and flush with a counting sink at 10 Hz for three hours. Expected and observed 108000 samples, 107999 m and five retained heights. Desktop shortcut --check and --helper --help passed. Imported load_route resolved to experiments/route_trial.py. No game, bike or QZ calls. Live disk timing and physical ride pending. Restore the matching private backup with game closed if rollback is required.
