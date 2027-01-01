# Decision log

Record date, status, reason and consequences. Append superseding entries and link experiment evidence when a proposal changes.

## 2026-12-28 · Phase 0

- Accepted · Local operation and optional Tudo transfer keep riding independent of a hosted service.
- Accepted · Start with QZ and a stock motorcycle to isolate telemetry and motion before custom assets. Gate resistance separately because a failed write can leave physical load unknown.
- Accepted · Record world paths first to avoid a dependency on a road graph. Keep GPS separate to preserve export meaning.
- Proposed · React, TypeScript, Tauri, Rust and CET Lua. Revisit after transport and vehicle probes. Native C++ requires evidence of a gap.
- Open · Select transport, power source, game control method, load envelope and distribution license after evidence review.

## Phase 0 follow-up · Proposed

**Accepted scope change** · Hands-free tracking on one prepared road is required for milestone 1. Manual steering is acceptable for developer capture only during the MVP workflow. A rider should be able to focus on pedaling. See the [game research](RESEARCH.md) for open control questions.

Use stock QZ first. Inspect a separate checkout pinned to the installed release if documentation is insufficient. Fork only for a reproducible upstream gap requiring a maintained patch.

## Phase 1 · Accepted

Exclude the helper's own key only during its tap. Preserve checks before and after, opposite steering and braking. Retain the stop reason on the HUD until capture ends.

Use the archived rider trace for the first turn comparison. Allow manual controls only after the read-only helper confirms preview. Retain live override behavior and reject preview-tagged telemetry in live mode.

Move from the marker-triggered pair to rider-enabled steering along the recorded loop. Store the original trace separately and advance by measured position. Use a consistent simulated cruise with a bend cap. Bound initial live trials to the first 225 units with manual propulsion and braking.

Keep V14 geometry and speed limits for comparison. Exclude captures without a sent correction from duration evaluation.

V14 uses a bounded angle and speed estimate for one opposing tap. Keep initial steering and cancellation gates unchanged. Validate straightening before repeated corrections. Route selection is sufficient for normal riding, including default turns at junctions.

Compare approach angle at recovery alongside speed before changing return timing again. The two manualV12 trials began at different lateral offsets.

Trial 120 ms for the opposing tap only at raw recovery speeds 8–9. Preserve the 100 ms baseline elsewhere and the original one-pair limit. Compare sustained drift and heading in game before widening the range.

Retain the temporary line for heading analysis. Assess the offset after crossing before allowing repeated correction pairs.

Temporarily select manualV12 for the HUD and steering together. Preserve the original chord and both local traces. Keep the test gates fixed longitudinally.

Review line placement with the rider before treating the manual offset as a controller error.

Keep the V12 guide for manual alignment trials before the next live steering correction.

Show a positioning hint during mounted capture outside the guide corridor. Disable a failing draw callback for the rest of the capture and record the first error.

Show the test line and motorcycle together during manual capture. Keep the guide observational. Evaluate ordered checkpoints for future route progress alongside dense recorded steering samples.

Replay the paired trace before another controller trial. Evaluate residual heading and sustained offset after release alongside the minimum error.

Continue recorded-line tests without requiring traffic flags. Pinned motorcycle navigation succeeded while both flags stayed false.

Keep both traffic flags diagnostic only. The first manual shoulder test showed no transition, so use measured path offset for steering.

Use a five-second rider-enabled window with a speed trend check. Log traffic lane flags for observation only. Keep steering geometry independent of unverified lane status.

Prefer a rider-enabled trigger window over requiring a precise marker instant for the next probe. Retain cancellation on low speed.

Bound heading recovery to one opposing tap within 2.1 seconds of the marker, gated by observed release and current convergence. No repeated steering loop.

Score lateral convergence and heading recovery separately. Begin straightening before crossing the line to account for steering response delay.

Show immediate request or skip feedback on the HUD. Allow another try after a skip but limit successful request writes to one per capture.

Use one rider-triggered direction decision on the Las Palapas chord. Skip aligned poses and large deviations. Evaluate heading and offset before repeated corrections.

Compare steering trials at equal offsets from TurnX onset. Keep a common initial gain pending matched-speed repetitions.

Require the armed direction and CET request to agree so an outdated logger cancels the attempt.

Retain the one-shot digital input path for a mirrored right trial before considering repeated corrections. Calibrate against observed motion.

Replace F7 polling with a short-lived CET file request triggered during recording. Ignore preexisting requests at helper startup.

Use a rider-assigned CET marker to timestamp steering requests on the pose clock.

Verify trigger reception with a parked check before repeating the moving pulse. Require an explicit helper mode.

Use a rider-triggered keyboard pulse to test basic steering authority before graded control. This only checks a digital input.

Invert the sign of left-positive XY curvature when comparing with TurnX. Validate gain and delay separately before commanding steering.

Retain TurnX and left_stick_x after the discovery window to compare normalized steering with stick movement over longer rides.

Require both directions and return to neutral before using an observed axis as a steering reference.

Keep the detour trace for input research. Test traffic suppression separately from steering so a recorded detour does not become the intended lane.

Compare manual inputs with offline steering geometry before enabling steering writes. The earlier automatic trace can validate parsing and geometry but cannot establish input authority.

Pause command polling after V6. Prioritize recorded-path steering feasibility because the exact lookup also missed active AutoDrive.

Try the exact command returned by the autonomous update type once before shifting to recorded-path tracking. Pace remains a physics output. A speed ceiling alone cannot demonstrate effort-driven coasting and stopping.

Inspect the autonomous update alongside the patrol type to distinguish shared fields from route-specific candidates.

Deprioritize polling AI command families for pace. Investigate the autonomous driving update type before attempting vehicle writes.

Poll vehicle and general AI command families every half second and at sampled mode changes. Keep the matched handle state distinct from the family execution flag.

Inspect queued and executing commands separately. A queued command may be waiting and cannot by itself prove control of the motorcycle.

Inspect the mounted AI agent for an existing pace command before issuing any replacement route. A replacement could change steering ownership.

Preserve observed rider takeover through coast-down even when the final position is close to the pin.

Treat pin proximity and subsequent tracking loss as supporting arrival evidence. Give rider input priority and check actual rest separately.

Use positive Decelerate during forward AutoDrive as takeover evidence even if released before the next mode sample. Do not infer arrival from missing input alone.

Interpret Decelerate in context of signed speed. Retain the last pin distance reference during a capture if tracking clears.

Validate brake input at rest before comparing moving takeovers. Inventory map methods before selecting a destination reader.

Do not classify arrival from animation event count or braking duration. Investigate navigation state and rider input independently.

Log event types for the sampled mount across the ride so late mode changes retain preceding context. Group consecutive repeats per update and report dropped groups at the 10,000-row event threshold.

Defer speedInTraffic changes. Identify events associated with observed AutoDrive transitions first.

Count mounting and queue callbacks separately so a silent observer cannot be mistaken for proof that AutoDrive bypasses the destination event.

Check stock use of vehicleDriveToPointEvent before considering it for pace control. Field presence alone cannot establish live control.

Use a separate inspection hotkey so controller discovery requires no driving or repeated pose capture.

Track actual stopping separately from AutoDrive engagement. Require independent evidence before labeling a disengagement as successful arrival.

Check a second steady speed against the 65 mph observation before choosing a HUD conversion.

Keep observed raw speed in world units per update second pending HUD calibration. Use Badlands as the first baseline for the next controller comparison.

Capture mode and raw speed separately to preserve existing pose rows and verify takeover before testing commands.

Inspect once per capture at the first mounted sample to support both starting positions.

Inspect the mounted type before attempting speed changes to keep the stock AutoDrive baseline reproducible.

Preserve manual accelerator and brake takeover. [Both cancel AutoDrive](../experiments/PHASE1.md), so investigate independent speed targets before considering custom steering.

Use the winding hill trace for geometry checks only. Require a separate clean reference for steering evaluation because rider deviations would become steering targets.

Export bounded pose captures on stop to allow inspection while the game stays open. Keep CET logging as fallback.

Keep the observer subscribed through idle zeros so it can detect renewed effort. Recovery of telemetry alone cannot rearm vehicle control.

Treat DirCon packet arrival as evidence of QZ transport availability only. [Idle shutdown](../experiments/PHASE1.md) showed that updates can continue after the bike powers down.

Exclude drafting at the rider's request. Nearby traffic and other riders never reduce aerodynamic drag.

Use QZ DirCon notifications for the first telemetry probe. The installed iPhone build exposed live cycling data without MQTT or a fork.

Begin with independent read-only probes and dependency-free Node experiments. Keep the game logger isolated from bike data until steering and braking are proven.

## 2026-12-29 · Phase 1 follow-up

- Accepted · Keep a documented local default launch profile for `route_trial.py` + QZ, with only route path and game PID treated as routine per-run variables.


[First-right steering review](NATIVE_STEERING.md) · Retain analog steering. V33 completion is rider-session history. The available local trace ends early. Offline replay completed with 1.075 m peak error. Native point commands leave junction travel to game AI.


Use fresh watts with a persistent SI speed state. Keep wheel speed diagnostic. Grade affects virtual motion only. A fresh zero coasts and missing power ends active assistance.


[Full loop](../experiments/PHASE1.md#full-loop-recording-and-trial) · Follow the loaded course once by default. Reserve --first for 225 m checks. Longer time limits require the repository logger update.


[Mid-loop pause](../experiments/PHASE1.md#mid-loop-pause) · Explicit route toggle restores local progress after position and heading checks. Offline only.

2026-12-30 · Keep the low-speed lateral guard at 1.9 m. Allow brief heading lag into tight turns and faster stick reversal based on the [roundabout replay](../experiments/PHASE1.md#roundabout-reversal).

2026-12-30 · Allow ordinary deceleration during live steering. Keep handbrake takeover. Limit game braking to sharp-corner overspeed with QZ. Use route curvature independently of trainer load and grade.

## 2026-12-30 · Switchbacks baseline

Keep the completed downhill steering and curvature preview as the comparison for future route changes. Preserve the existing grade scale and level 12 cap. A clean parked refusal may preserve prior arming. A live fault requires explicit rearming. Record trainer commands and observed physical load separately from pace targets. [Ride evidence](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry)

## 2026-12-30 · Route comparison and UI priority

Retain the completed Switchbacks 01 reference for comparisons. Keep the gentle copy private and optional because the traffic flags cannot establish lane clearance. The rider chose [HUD design](UI_UX.md#first-rider-hud-preview) next. Physical resistance recovery remains open independently.

## Live climb HUD

Keep the removable CET overlay separate from control. A read-only QZ observer supplies watts and cadence. Log-derived resistance status cannot confirm physical load.

Count real zero watts through a stop. Preserve fresh power during position gaps shorter than 0.55 s for workout accounting. Break the rolling window on missing power or explicit stop. Leave TSS blank pending rider FTP.

## Virtual ride recording

Use captured virtual positions when available and route-derived ascent and distance. Keep FIT processing outside the motion controller. Require explicit rider confirmation for Tudo delivery.

## 2026-12-30 · Route library UI bridge

Use a file-based UI request bridge between CET Lua and the running route helper for route-library actions. Keep conversions and route validation in Python so saved routes match the existing helper format checks. Save generated captures/routes in `exports/` and allow route switching for the next steering toggle without restarting the helper.

Apply the gentle route smoother automatically during route save. For captures that nearly close a loop, attempt closure only when V1 spacing/grade constraints remain valid. Gate repeated laps behind an explicit rider toggle in the route panel.

## Ride history and explicit upload

Use a separate Python history worker. Explicit upload uses exact FIT bytes and an owner-scoped server content ID. Require confirmation for estimated file times and interrupted journals.

### HUD telemetry gaps

Keep the short route display hold in CET only. Recording and control consumers continue reading raw telemetry.

## Capture totals · 2026-12-31

Use log precision and incremental metre-based elevation smoothing in CET. Keep the original trace totals visible and report final geometry through the existing helper response. This avoids replaying 100 smoothing passes per update or changing the V1 schema.

## Capture HUD

Read formatted capture totals through CET GetMod so capture display works independently of the ride helper. Hide on successful trial start through capture end to avoid clutter during pauses.

## Parked route selector

Use a native Codeware popup for parked browsing and keep the CET overlay for editing captures. Give Ink the input context and use one distance cursor for XY and height. Keep selection separate from the trial toggle. Capture-only validates without enabling ride controls.

## Parked switch and first steering row

A route replacement during idle UI polling ends the waiting follower. Preserve the existing bridge latch only when clean. Active switches and uncertain load retain the fault path. Match OFF only in the leading steering or preview state field. Continue displaying resistance warnings in guidance.

## Simulator guidance row

Send guidance directly from CyberCyclePose to the main HUD independently of the ride.txt feed so parked corrections survive a stopped observer row. The simulator checks in on draw. After 250 ms without a check-in the original game feedback and guide resume.

## Parked selector and HUD rider review

Keep the rider-approved controller selector and guidance row. Track in-session resistance recovery separately under [Milestone 2](ROADMAP.md). Keep manual arming and the fault latch in place.

## Route start travel and waypoint

Defer automatic travel and waypoint guidance at the rider’s request. Keep route loading separate from movement. Any future travel action requires explicit rider confirmation.

## 2026-12-31 Ride save status

Keep the latest finish result beside private rides. Restore from verified FIT and receipt evidence without replaying uploads. The existing CET panel reads the same single-line protocol.

### Full ride picker after restart

The initial picker fix opened exports to match the save destination. The 6th Street default below supersedes that choice. Keep native file browsing for older routes.

## Parked ride saving and restart recovery

Keep the ride ID stable across naming, export and retry. Store the local display name separately. Reconcile the last requested ride with verified FIT and receipt on startup. Treat an upload marker as uncertainty. Require a new explicit confirmation for transfer. Keep the parked popup independent of route browsing and the CET overlay.

## Keyboard ride names

Route keyboard characters through the topmost Save Ride popup only while Ride name is selected. Keep the controller picker. Accepting the draft returns to local save with a separate confirmation.

## Full ride and Save Ride follow-up

Keep the desktop picker and use the private 6th Street route as the default when present. The launcher passes the selected file directly to the trial, HUD and FIT recorder. Capture only validates in-game selections. Preserve the separate rider toggle.

Use one session-only Pose hotkey for both alignment displays. Filter routine line cues at display time so the observer and steering still receive the complete route status. Keep the existing font sizes and compress vertical spacing.

Place Route between Workout and Resistance on the left to avoid covering objective text beneath the minimap. Keep the full route width for checkpoint counts.

Retain the bottom ride panel and left Route stack following the [rider check](../experiments/PHASE1.md#live-hud-check) after CET reload.

Use the parked route picker and existing name input for route conversion. Require review before sending a tokenized save request. Keep ride naming separate and share conversion with legacy save_route requests.

Refresh F7 on a successful save reply and preview the matching filename without loading it. Keep manual refresh for recovery.

## Recorded seam and continuous steering

Supersedes the near-gap closure and exception handoff in V1. Require the rider switch, saved intent and compatible recorded geometry. Keep the local follower across the seam, arm away from the join and confirm outbound movement before credit. Retain the original single-pass finish and the existing segment fault lifecycle. Use separate cumulative and lap-relative metres. See the recorded seam replay in experiments/PHASE1.md.

Keep the parked lap preference by route hash separately from effective mode. An unrelated startup route must neither inherit laps nor erase the saved choice.

Use a single confirmation for F7 route replacement and lap choice. The helper owns eligibility and persisted mode. Preview, navigation and cancellation leave the parked setting alone.

Show current lap beside LIVE RIDE from active helper progress. Use the existing alignment toggle for routine steering cues and fallback text. Keep manual takeover, parked instructions and load warnings visible.

## 2027-01-01 - Ride startup and Peaceful Rides

Skip the desktop picker when local-data/6th-street.json exists. Keep parked F7 replacement, QZ confirmation, explicit arming and the separate trial toggle. The cause of the previous QZ failure is unconfirmed.

Apply Peaceful Rides explicitly with the game closed. Pair NightCityGhostMode's saved ON/OFF with the random chase YAML enabled or renamed to .yaml.disabled. The setting persists across launches and has no authority over resistance or faults.

## Pre-game mode selection

Replace manual Apply with mode selection. Regular play restores normal spawning and random chases and exits. Capture only and Full ride prepare both mods before game startup. Reopen while parked to start helpers only when both saved settings are On. Changing modes requires closing the game if the desired configuration differs. Saved state cannot prove runtime activation.

## Long rides
Renew steering timeouts with motion and progress. Preserve rider stop controls and append capture blocks within one clock. Use independent track boundaries for reconstruction and never extend virtual distance with bike speed.

## Gearing priority and long ride installation

Prioritize gearing alongside resistance recovery. Separate virtual shift behavior from the physically verified S29 range. Keep the level 12 ceiling pending rider verification.
