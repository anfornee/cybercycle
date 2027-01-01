# Research register

See the [Tour de Night City 1.1.2 local review](TOUR_DE_NIGHT_CITY_REVIEW.md) for the package layout, rights and follow-up investigation.

Initial review, 2026-12-28. These links identify starting points. No hardware or game tests have run.

- [QZ](https://github.com/cagnulein/qdomyos-zwift) — Bridge project. Trace the installed build’s S29 data sources and external access options.
- [GTBikeV](https://www.gtbikev.com/) — Cycling mod precedent in GTA V. Study rider workflow only.
- [REDmodding wiki](https://wiki.redmodding.org/cyberpunk-2077-modding) — Check mod setup and patch compatibility.
- [CDPR modding docs](https://github.com/CDPR-Modding-Documentation/Cyberpunk-Modding-Docs) — Review supported mod packaging and distribution guidance.
- [Cyber Engine Tweaks](https://wiki.redmodding.org/cyber-engine-tweaks) — Lua framework. Check lifecycle and available bindings against the installed version.
- [RED4ext](https://github.com/WopsS/RED4ext) — Candidate native extension framework if Lua experiments fail.
- [WolvenKit](https://wiki.redmodding.org/wolvenkit) — Investigate later asset import and packaging.

## QZ telemetry candidate

The [upstream WebSocket guide](https://raw.githubusercontent.com/cagnulein/qdomyos-zwift/master/docs/40_web_socket_api.md) describes a default workout event roughly once per second and shows speed and watts. This is a sample contract on a moving branch. Installed platform support, endpoint, field freshness, S29 power provenance and behavior on bike loss remain unknown. Check the matching release before connecting.

## Hands-free riding · Desk research

- [CDPR update 2.3](https://www.cyberpunk.net/en/news/51674/update-2-3-patch-notes) documents on-road AutoDrive to a pin or objective and free roaming without a destination. Combat and heavy damage disable it. The motorcycle mention under paint customization does not establish AutoDrive support for our chosen bike. No precise trace or speed API is established by these notes.
- [Night City ADS](https://github.com/usermbzlj/night-city-ads#readme) describes pin-based driving with a configurable speed target. Its controls section says throttle or braking exits the mode. This suggests testing a speed setpoint before trying to layer throttle over automation. Confirm bike support, minimum speed, stop behavior and callable interfaces independently.
- [NightCoop vehicle input experiment](https://github.com/xamionex/NightCoop-IDriveWithYou/blob/main/README.md) describes forwarding throttle, brake and steering for cars. Its [compatibility notes](https://github.com/xamionex/NightCoop-IDriveWithYou/blob/main/NexusMods.bbcode) describe build-specific input offsets. This is a native integration precedent with patch maintenance costs. Motorcycle behavior remains open.
- [CET lifecycle guidance](https://wiki.redmodding.org/cyber-engine-tweaks/upgrade-guide) covers observing actions and accessing the player during updates. Inspect the installed build for pose and command availability. Observation alone cannot establish write authority.

These are published claims and design leads. Record exact revisions and review licenses before adopting dependencies or code.

## Evidence and release review

[Rider and custom vehicle source map](TOUR_DE_NIGHT_CITY_REVIEW.md) traces the vehicle record, pose selection, limb targets, cadence-driven crank, road-speed wheels and reload recovery in the local manual package.

[First live attempt](../experiments/PHASE1.md) recorded a right key press and immediate release. Simulated held-key feedback reproduced the helper conflict.

[Manual first turn replay](../experiments/PHASE1.md) recovered pose tracking after an unintended preview override. Proposed turn timing on rider poses cannot validate autonomous steering response.

[Long loop replay](../experiments/PHASE1.md) covered both steering directions at fixed and bend-aware speeds. The recorded path tests projection, while the simulated delay and steering gain are assumptions pending live measurements.

[Three V14 captures](../experiments/PHASE1.md) showed that the end-of-section message hid earlier pacing constraints. No return timing was tested.

[V14 two-ride fit](../experiments/PHASE1.md) uses comparable return speeds and different approach angles. It cannot identify speed dependence independently. Use the same temporary line for a live comparison.

[Tuned live comparison](../experiments/PHASE1.md) showed a 127 ms observed return and residual drift with a larger initial error. The earlier projection assumed an identical approach.

[Recovery timing projection](../experiments/PHASE1.md) uses the measured V13 return turn as a local gain estimate. Live response at 120 ms remains open.

[V13 manual reference trial](../experiments/PHASE1.md) reached the fitted line with a smaller residual angle than the previous paired ride. Starting errors and speeds differed.

[V13 reference replay](../experiments/PHASE1.md) verified the manual fit on its training samples. Independent ride alignment remains untested.

[Manual HUD ride](../experiments/PHASE1.md) showed a persistent left offset despite a nearly parallel heading. Physical lane center remains unknown.

Rider confirmed [V12 HUD visibility](../experiments/PHASE1.md) in game after the compatibility fix.

[V11 live log and V12 replay](../experiments/PHASE1.md) showed the installed CET environment lacked the bit global used by the first HUD mock. Verify actual visibility separately.

[CDPR Update 2.1](https://www.cyberpunk.net/en/news/49597/update-2-1-patch-notes) confirms replayable races. The local vehicle and driving reports did not expose a race checkpoint interface by name. [Local route gates](ROUTE_BUILDER.md) can be tested with pose data alone.

[Line guide replay](../experiments/PHASE1.md) uses the [CET ImGui bindings](https://github.com/maximegmd/CyberEngineTweaks/blob/master/src/sol_imgui/README.md). Verify readability with the overlay closed.

[V10 paired trial](../experiments/PHASE1.md) showed residual inward heading after both taps, followed by a line crossing. Comparing pose to the reference distinguishes momentary proximity from sustained tracking.

[Pinned comparison](../experiments/PHASE1.md) found the same false flags during active AutoDrive as during manual travel. Neither indicated navigation engagement in these runs.

[Manual road-to-shoulder trial](../experiments/PHASE1.md) found neither traffic flag distinguished the two surfaces on the tested motorcycle.

GOG 2.51 vehicle-api.txt exposes IsInTrafficLane and HasTrafficSlot as boolean queries. [V10 trial](../experiments/PHASE1.md) checks their behavior. [Night City ADS](https://github.com/usermbzlj/night-city-ads) describes a lane corridor layered on stock navigation. Neither source establishes a player-accessible lane centerline.

[V9 ride](../experiments/PHASE1.md) slowed below the recovery floor before reaching the straightening point. Rider reported difficulty maintaining speed and alignment together.

[V9 replay](../experiments/PHASE1.md) identified an opposing tap opportunity before the line crossing. Resulting heading requires a live ride.

[Las Palapas live correction](../experiments/PHASE1.md) reduced lateral error before the next steering input. Neutral input did not restore parallel heading.

[First route attempt](../experiments/PHASE1.md) recorded nine rejected requests. Check native HUD feedback with CET closed on the next run.

[Las Palapas recording](../experiments/PHASE1.md) stayed within 0.266 horizontal units of the reference chord. Replay verified no requests on the original line at simulated test speed.

[Paired steering pulses](../experiments/PHASE1.md) yielded opposite heading changes and neutral release in both directions. Speed dependence remains unresolved.

Local r6/config/inputUserMappings.xml maps vehicleSteerRight to IK_D. [Right pulse](../experiments/PHASE1.md) checks the live mapping.

[Live left tap](../experiments/PHASE1.md) confirmed external digital input reached TurnX and neutral with a corresponding left heading change.

[Parked marker check](../experiments/PHASE1.md) confirmed an apostrophe timestamp in Capture v8. Live delivery of A remains unverified.

[F7 follow-up](../experiments/PHASE1.md) verified one focused press in check mode. Original ride timing remains unknown.

[F7 trial](../experiments/PHASE1.md) ended with the helper still waiting. Game response to a delivered pulse is unknown.

Local r6/config/inputUserMappings.xml maps vehicleSteerLeft to IK_A by default. [One-shot trial](../experiments/PHASE1.md) checks actual response with the controller connected.

[Moving controller trial](../experiments/PHASE1.md) showed negative TurnX with increasing XY heading and positive TurnX with decreasing heading on the tested motorcycle.

[Isolated stick retry](../experiments/PHASE1.md) confirmed signed TurnX and neutral releases. Vehicle response to programmatic input is still unknown.

[V8 input trial](../experiments/PHASE1.md) exposed left_stick_x but lacked a bidirectional sweep. The action also coincided with popup_axisX, so vehicle steering ownership remains unverified.

[Ghost Mode](https://www.nexusmods.com/cyberpunk2077/mods/38596) advertises ambient traffic and crowd removal. Compatibility, existing queues and scripted vehicles need testing. [Controller reference](../experiments/PHASE1.md) included obstacle avoidance.

[Recorded steering reference](../experiments/PHASE1.md) produced offline curvature estimates. The installed motorcycle report lacked a clear steering setter. Test action visibility before choosing an input adapter.

[V6 live result](../experiments/PHASE1.md) confirmed three declared speed fields but no readable command instance on the monitored agent.

[Parked update inventory](../experiments/PHASE1.md) resolved speed bounds on the update type. Whether stock AutoDrive consumes them continuously remains open.

Local driving-api.txt named AIDriveToPointAutonomousUpdate and AIDrivePatrolUpdate as agent setter argument types. [Inventory trial](../experiments/PHASE1.md) checks their declarations. Active ownership remains unknown.

[V5 live comparison](../experiments/PHASE1.md) found no queued or running command via either base lookup during 18.6 s of observed AutoDrive. The logged motorcycle speed measures motion.

[V5 command comparison](../experiments/PHASE1.md) uses the mounted inventory's read-only command lookups. Synthetic transitions verified logging only.

[Mounted agent result](../experiments/PHASE1.md) confirmed command lookup methods on the motorcycle. The community drive-to-point type name did not resolve in DumpType.

A [community Auto Drive example](https://www.nexusmods.com/cyberpunk2077/mods/14680?comment_id=146205819&tab=posts) suggests AIVehicleDriveToPointCommand.speedInTraffic. [Local agent inventory](../experiments/PHASE1.md) will check the type. Stock motorcycle use and live updates remain unknown.

[Approach brake](../experiments/PHASE1.md) retained a tracked pin near rest after rider input. The test did not reproduce the automatic arrival distance at mode exit.

[V4 arrival](../experiments/PHASE1.md) showed mode clearing before pin loss and near-rest. The earlier moving takeover retained tracking and had Decelerate input. One pair does not establish reliable thresholds.

[Moving brake trial](../experiments/PHASE1.md) confirmed Decelerate and continued manual pin tracking across AutoDrive cancellation. Horizontal distance is straight-line distance.

[Parked observation](../experiments/PHASE1.md) identified Decelerate during reverse and two map getters. Moving brake behavior remains open.

[WolvenKit player action example](https://github.com/WolvenKit/cet-examples/blob/main/player-actions/init.lua) demonstrates observing PlayerPuppet.OnAction. [V3 trial](../experiments/PHASE1.md) tests whether motorcycle braking reaches that callback.

[Two live v2 runs](../experiments/PHASE1.md) shared an animation event before deactivation. No unique mounted queue signal identified arrival.

[Timeline mock](../experiments/PHASE1.md) verified the log format and filtering with simulated callbacks. A live comparison is required to identify arrival-specific signals.

[Stock event result](../experiments/PHASE1.md) confirmed an active queue observer without a matching destination event during a 22-second AutoDrive interval.

[CET patch notes](https://wiki.redmodding.org/cyber-engine-tweaks/patch-notes) describe Observe as a before-hook. [Stock event observation](../experiments/PHASE1.md) tests whether the inherited QueueEvent is visible to it.

[Driving inventory result](../experiments/PHASE1.md) identified speedInTraffic on a destination event. Its use by player AutoDrive, units and mid-route effect remain unknown.

[CET scripting source](https://github.com/maximegmd/CyberEngineTweaks/blob/master/src/scripting/Scripting.cpp) exposes DumpType. The [controller inventory](../experiments/PHASE1.md) checks candidate types on the local build.

[Pinned arrival](../experiments/PHASE1.md) and manual braking both showed the mode flag clearing at speed. The flag alone cannot identify the cause or establish rest.

[Rider HUD clarification](../experiments/PHASE1.md) confirms mph. The dashboard conversion remains provisional.

[Badlands capture](../experiments/PHASE1.md) confirms observed mode transitions and raw speed agreement with pose change. HUD scaling remains open.

[Mounted inspection retry](../experiments/PHASE1.md) verified two candidate readers in the local vehicle type. Their live behavior remains untested.

[Mount timing trial](../experiments/PHASE1.md) produced vehicle poses without an API report when capture began on foot.

Local GOG Cyberpunk2077.exe ProductVersion reported 2.51. [Mounted API inspection](../experiments/PHASE1.md) will check exposed methods before testing authority.

[Motorcycle baseline](../experiments/PHASE1.md) confirmed both input cancellations on the rider's setup. [AutoDrive Unleashed](https://www.nexusmods.com/cyberpunk2077/mods/41645) advertises a raised speed limit. Whether the active controller accepts dynamic reductions to zero remains open.

[Mounted hill trial](../experiments/PHASE1.md) confirmed in-session export and changing vehicle position and orientation through turns.

[On-foot trial](../experiments/PHASE1.md) verified the CET hotkey with the overlay closed. The mod log became readable after exit.

[Wake trial](../experiments/PHASE1.md) showed fresh cadence and power on the original subscription after hand pedaling resumed.

[Idle shutdown observation](../experiments/PHASE1.md) distinguishes QZ stream availability from physical bike connectivity. Active-effort dropout behavior remains unknown.

[QZ packet definitions](https://github.com/cagnulein/qdomyos-zwift/blob/master/src/devices/dircon/dirconpacket.h) and [service mapping](https://github.com/cagnulein/qdomyos-zwift/blob/master/src/devices/dircon/dirconmanager.cpp) informed the [live DirCon test](../experiments/PHASE1.md). The iPhone advertised 1826, 1818 and 1816. Subscribing to 2AD2 yielded indoor bike notifications.

Phase 1 references include the [CET installation instructions](https://wiki.redmodding.org/cyber-engine-tweaks/getting-started/installing), [console guide](https://wiki.redmodding.org/cyber-engine-tweaks/console/console) and [QZ workout and discovery guide](https://github.com/cagnulein/qdomyos-zwift/blob/master/docs/40_web_socket_api.md). QZ documents a dynamic port and a treadmill example. Verify bike fields independently. See [offline observations](../experiments/PHASE1.md).

For each finding record URL and revision, environment, observation, counterexamples and remaining uncertainty. A source symbol alone cannot establish device behavior.

[DirCon route-trial runs](../experiments/PHASE1.md) now use `--qz dircon://192.168.0.153:36866` and showed live indoor-bike telemetry (`speed`, `cadence`, `watts`) driving analog throttle/coast through the first steering section to `End of steering section`.

Next evidence focus:

- Longitudinal speed model calibration from SI power balance using rider mass `90.7 kg`, rider height `1.78 m`, bike mass and spline grade. Flat-road anchors: `165–170 W @ 18–19 mph` and `190–200 W @ 20–21 mph`.
- Merach S29 resistance mapping safety behavior with `BASE_FLAT_RESISTANCE = 5` (1–16 scale), bounded write rate, stale-signal unload and explicit rider arming before any live resistance command.
- Ghost Mode-assisted route validation before `.FIT` export and route checkpoint segmentation work.

Before distribution review current publisher game and fan-content terms, each dependency license including QZ, tooling and FIT SDK terms, attribution, source obligations and bundling permissions. Track asset provenance. Exclude extracted game content and third-party binaries from packages until redistribution rights are established. Prefer linking to required tools. Project licensing and permitted release channels remain undecided.


[First-right steering review](NATIVE_STEERING.md) · Retain analog steering. V33 completion is rider-session history. The available local trace ends early. Offline replay completed with 1.075 m peak error. Native point commands leave junction travel to game AI.


[Offline speed checks](../experiments/PHASE1.md#qz-power-to-speed) use the roadmap benchmarks. QZ watt accuracy, frozen positive effort and motorcycle trigger response remain open.


[Full loop](../experiments/PHASE1.md#full-loop-recording-and-trial) · Follow the loaded course once by default. Reserve --first for 225 m checks. Longer time limits require the repository logger update.


[Mid-loop pause](../experiments/PHASE1.md#mid-loop-pause) · Explicit route toggle restores local progress after position and heading checks. Offline only.

[Roundabout pose and simulation](../experiments/PHASE1.md#roundabout-reversal) · The delayed steering model missed the live dropout at 5.85 m/s. Use recorded projection checks alongside speed sweeps.

[Switchbacks downhill](../experiments/PHASE1.md#switchbacks-downhill--brake-and-bend-preview) · Recorded eight-metre chords distinguish the tighter final turn. Rider-reported banking is unmeasured.

[Switchbacks finish and moving retry](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) · The final route results reached 1053.72 m. QZ delivered 186 samples but the helper sent zero resistance commands. A successful steering finish alone cannot validate physical load control.

[Gentle switchbacks comparison](../experiments/PHASE1.md#gentle-switchbacks-comparison) · The candidate reduced variation in turn angle by 43% with 6.45 cm maximum movement. Both paths had the same fixed-speed completion counts. The two [traffic flags](ROUTE_BUILDER.md#finding-a-lane--proposed) gave no lane-edge distances.

## Climb HUD evidence

The read-only DirCon observer received cadence alongside the waiting helper. See the [ride tests](../experiments/PHASE1.md#live-climb-hud) and [position gap replay](../experiments/PHASE1.md#normalized-power-replay). For calorie estimation see [TrainerRoad on calories and power](https://support.trainerroad.com/hc/trainerroad-support/articles/115005942826-calories-and-power).
Garmin activity format https://developer.garmin.com/fit/file-types/activity and local Tudo lib/rides/import.ts plus lib/parseFit.ts. Test with processRideFile using an in-memory File. Session totalAscent drives gain. Missing coordinates parsed as null.

## Route library UI bridge evidence

Local offline verification on 2026-12-30:

- `python -m unittest tests.route_trial_test -q` passed with new route-library tests.
- New helper parsing converts latest `CCPose` capture rows into V1 distance-sampled route JSON using the same gap and spacing constraints as existing tooling.
- UI request commands (`save_capture`, `save_route`, `load_route`) write status rows to `ui-status.txt` for CET panel feedback.

Assumption: CET `ImGui.InputText` behavior in the installed build matches current panel usage. Question: confirm in-game panel readability and request timing during a live helper session.

2026-12-30 follow-up: helper now polls UI requests while waiting for route toggles, preventing stale route-save status from persisting between rides. Offline tests cover save/load plus lap-mode request handling and loop closure metadata.

### Night City overlay

[Navigator coordinates](https://github.com/ceepu45/nightcitynavigator/blob/main/src/gameinterface.rs), [copyright](https://nightcitynavigator.com/copyright) and the [Navigator map](https://nightcitynavigator.com/) layer U, XYZ Night City raster. Data terms and tile hosting permission are separate checks. Offline short ride readback via Tudo processRideFile and readRideRoute returned matching sample and route coordinates. See experiments/PHASE1.md.

## Archived ride timestamps

Offline evidence: compare LastWriteTime minus final elapsed for paired private route results and poses. Both resolve to the same local start second on the latest archived switchbacks run. Creation time reflects a later copy.

### HUD telemetry gaps

Reproduce the flicker offline by following a valid ride.txt row with changing sequence numbers, unavailable speed and distance, and fresh watts. The mirror gates progress on the game status while QZ stays independent. The exact cause of each live gap is unconfirmed.

## Capture geometry · 2026-12-31

[Offline replay](../experiments/PHASE1.md#capture-totals) reproduced a shorter closed path. In experiments/route_trial.py inspect route_from_capture_log and compare route_totals on its path against _capture_points last distance. Closure distributes XYZ drift and resamples.

## Capture HUD

CyberCycleHUD reads CyberCyclePose.captureStatus on draw. Reproduce with the pose hotkey followed by the recorded route hotkey while mounted. Confirm cross-mod lookup in CET per experiments/PHASE1.md.

## Parked route selector

[Codeware UI and Input/Key](https://github.com/psiberx/cp2077-codeware/wiki) and the installed Codeware.UI.reds define the modal lifecycle. In r6/config/inputUserMappings.xml the stock photo shortcut uses both sticks. The selector instead detects a double right-stick release on a mounted, stationary player. Verify controller input conflicts and focus in game. See [replay results](../experiments/PHASE1.md#parked-route-selector).

## Parked switch and first steering row

Match driving-events route start and stop rows against the helper stdout and route results. A Target or Actual speed as a stop reason is the text following the nested Resistance OFF field. Replay a normal lap row containing that warning and compare it to a terminal Steering | OFF row. See [evidence](../experiments/PHASE1.md#parked-switch-and-first-steering-row).

## Simulator guidance row

The rider screenshot places the game notification behind the main metrics. The event string Parked alignment | Move left 0.5 m | Turn left 15 deg provides a reproducible case. See [offline HUD replay](../experiments/PHASE1.md#simulator-guidance-row).

## Parked selector and HUD rider review

Rider confirmed the parked library and integrated ride messages work in game. The rider also reported that resistance remained off with no in-session recovery. The cause of that remaining state is unconfirmed. See the [rider review](../experiments/PHASE1.md#parked-selector-and-hud-rider-review).

## Route start travel and waypoint

The [parked checks](../experiments/PHASE1.md#route-start-travel-and-waypoint) distinguish a successful nearby move from cross-map recall. A matching vehicle record did not guarantee the same entity or the requested heading. The cause of the missing minimap marker remains unknown.

## 2026-12-31 Ride save status

The first full ride left a verified FIT and an upload marker while the panel showed save progress. The marker precedes the request. Offline restart coverage in tests/ride_history_test.py exercises interrupted saves, timeouts and receipt recovery with mocked uploads.

### Full ride picker after restart

In experiments/route_trial.py, save_route writes exports. route_preview.folders(None) searches exports before local-data. Reproduce with python -B -m unittest discover -s tests -p ride_launcher_test.py.

## Parked ride saving and restart recovery

The two partial journals had continuous one-second timestamps. In memory, encoding each journal reproduced its FIT byte for byte. SDK verification and independent CRC decoding passed. Both local receipt IDs matched the corresponding FIT digest. The final cached History marked failure before the later receipt. The live panel still showed initial progress and its temporary file held the same ride's fallback error. A failed status replacement fits the artifacts. The exact OS error, timing of remote acceptance and number of attempts are unknown.

## Keyboard ride names

The single route command slot can overwrite rapid keystrokes. The name editor queues characters and maps R to text while editing. Replayed mixed-case typing, digit, space, hyphen, backspace, cancel, blank, maximum length and controller edits with mocked popup widgets.

## Full ride and Save Ride follow-up

The first and last partial saves had matching local receipts. The rider later reported a successful short ride, save and explicit Tudo import using the new popup. Reopening QZ preceded successful riding. The connection refusal cause remains unknown.

[Bottom HUD replay](../experiments/PHASE1.md#bottom-hud-replay) traced observer field 16 to the NP W label. A stale power sample preserved completed windows. Parked rejoin cleared them.

The rider screenshot showed Route overlapping the objective beneath the minimap. See the [left column replay](../experiments/PHASE1.md#left-column-replay).

Retain the bottom ride panel and left Route stack following the [rider check](../experiments/PHASE1.md#live-hud-check) after CET reload.

[Parked route save](../experiments/PHASE1.md#parked-route-save) exercised the selector with mocked commands and synthetic capture segments. Game input focus remains a live check.

The [parked save check](../experiments/PHASE1.md#parked-route-save) exposed a manual refresh step after successful keyboard entry. The picker previously showed a hint without requesting new rows.

[Live F7 verification](../experiments/PHASE1.md#live-f7-save-and-refresh) confirmed that the updated helper accepted save requests after restart and returned three Capture Only previews after a successful save.

## Reference loss at the lap boundary

On db4e7a5 inspect experiments/route_trial.py Follower.rejoin, Follower.step and follow. The old last-24-sample relaxation and last-12-sample exception handler used sample indices. The handler counted before validating the moving retry. Call parked rejoin on a synthetic straight at speed 5 with relaxed and allow_ambiguous enabled to observe the speed rejection. The panel echoed a mode file while the caller checked XY under 0.25 m independently of the saved flag. Review tests/route_loop_test.py for the replacement replay. Assumption: XY world units are metres. Open question: did the reported ride lose local projection before the retry or during handoff? Only a time-aligned seam trace can distinguish them.

Local toggle replay: acknowledged ON preceded an OFF rewrite at helper startup and later selector success. The old run_trial cleared the only preference on any ineligible route. Startup route identity was not recorded. See the restart regression in tests/route_loop_test.py.

F7 input mapping in game-mod/CyberCycleRoutes/CyberCycleRoutes.reds exposes left, right and back. selector.lua can consume these commands during confirmation without changing bindings. See tests/route_preview_test.py for the verified course and capture-only cases.

CyberCyclePose rideNotice previously constructed the mode/lap heading before checking hideGuide. CyberCycleHUD also drew AUTO STEER independently. Both paths now use the alignment preference. Read lap directly from the current trial row to avoid showing a prior ride count.

## Long ride evidence
Inspect the former routeTrial.start and elapsed checks in CyberCyclePose and the former TRIAL_SECONDS in route_trial.py. Reproduce the three-hour FIT and interrupted-tail check with python -B -m unittest discover -s tests -p ride_recovery_test.py. Compare positive-only and all-record means separately. Integer summary rounding remains device-dependent.

## Gearing priority and long ride installation

Compare experiments/route_trial.py QZBridge._send_level with docs/HARDWARE_INTEGRATION.md. The signed 16-bit payload for 13 is 82 00 hex. A signed low byte would change the value. The phone decoding path remains unverified.
