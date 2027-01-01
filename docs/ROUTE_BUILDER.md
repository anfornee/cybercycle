# Route builder proposal

## Parked route selector

In full ride mode, highlight a verified loop in F7 and press A or Enter. The confirmation displays the saved Infinite laps setting. Use Left or Right to toggle it, then A or Enter to load. B or Escape cancels the choice. Wait for the helper to confirm the route and ON or OFF. The CET panel reflects the same choice. Open courses and capture-only validation keep the standard confirmation. Update selector.lua and the Python helper together.


Start CyberCycle Ride and choose a helper mode. With CET closed, stop the bike, leave AutoDrive off and end capture and any route trial. Double-click the right stick within 450 ms or use F7. F7 also works while standing still on foot. Bring the game into focus before opening.

| Controller | Keyboard | Action |
| --- | --- | --- |
| D-pad up / down | Up / down | Browse routes, wrapping at the ends |
| D-pad left / right | Left / right | Move 1% of the course per tap. Hold to scrub. |
| LB / RB | Page Up / Down | Jump 10% backward or forward |
| A / Cross twice | Enter twice | Review the action and confirm |
| Y / Triangle | R | Refresh the library |
| B / Circle | Esc | Close without another action |

The left trace is the recorded line in local game coordinates. The right chart shows height relative to the start. The red square and the vertical cursor follow the same distance, including on overlapping roads. The cursor begins at the high point. White marks the start and red marks the finish. Closed routes can share these points. The samples simplify the display. The helper loads the full validated JSON path.

**Capture only** lets you browse and validate a route. **Full ride** loads 6th-street.json automatically and opens the desktop picker only if it is missing. F7 can replace the route while parked. Wait for Loaded, then close. Loading leaves the route trial off. A separate explicit trial toggle is still required. Press refresh after a save, a helper restart or a route edit. If the helper is missing, the selector times out. Save actions remain available in the CET library.

### Installation

Requires Codeware and REDscript alongside CET. Install `game-mod/CyberCycleRoutes/CyberCycleRoutes.reds` under `r6/scripts/CyberCycleRoutes/`. Copy both Lua files from `game-mod/CyberCyclePose/` and the HUD init file from `game-mod/CyberCycleHUD/` into the matching CET mod folders. Use the updated helper with `experiments/route_preview.py`. The capture loop must also poll `selector-request.txt` as in `experiments/ride_launcher.py`. Restart the game fully and restart the helper after updating. The native popup uses Ink via Codeware with CET Lua running in the background.

## Capture only

For a direct capture-only start, run this from the repository root in PowerShell with the configured Python interpreter:

```powershell
python -B -u .\experiments\ride_launcher.py --capture-only
```

Wait for Route library ready. Use Refresh route list to check the connection. Toggle pose capture to start and stop. Save the route before another capture. This mode handles library requests without a starting route, QZ, steering, resistance or FIT recording. Load only validates a selection for this session. Stop with Ctrl+C before opening CyberCycle Ride.lnk for a full ride. CyberCycle Ride.lnk opens a mode picker. Choose Capture only for the library alone or Full ride for the route, QZ and arming. Cancel or Escape exits. Stop the current session before switching. The installed launcher is local. The tracked copy in `experiments/ride_launcher.py` uses the optional CYBERCYCLE_QZ environment variable for the address suggestion.

### Optional turns

At a reviewed junction show the planned exit and any verified alternative. Keep the planned exit when the rider pedals through without input. Accept a deliberate alternative before the decision point, then follow its recorded continuation using the same steering and grade model. Test default, selected and late choices at the same junction. Defer an unavailable turn and stop on lost path confidence.

## Checkpoints · Proposed

The rider selects a course and pedals. Each checkpoint marks progress along the recorded path. Steering follows the intervening path samples, including bends where a straight shortcut would cross a building. Start with an ordered list of gates placed by distance along a reviewed trace. Allow a name, a split time and an optional turn cue. Rebuild gate positions after editing a copy of the path.

For the first experiment use local gates at the start, one bend and the finish. Derive the gate plane from the path tangent. Count a forward crossing only for the next expected gate, within horizontal and height tolerances and on the same route segment. Check the segment between successive poses to catch crossings between samples. Reject jumps across gaps, reverse travel, duplicate crossings and a second road directly above. Reset lap progress only after the last gate. Record finish crossing separately from the bike reaching rest.

Replay the same trace with delayed samples and a wrong turn. Verify one split per gate, no skip at a crossing and immediate manual takeover. Try visible road gates later if the game exposes suitable drawing tools. Keep custom route progress separate from the game's quest and race state.

## Finding a lane · Proposed

For a first course, fit a smooth path to one or more reviewed motorcycle traces. Compare passes by distance along the same road, direction and deck height. Reject detours and require review where traces disagree at a fork. A smooth path can still be off-center. Keep the chosen reference fixed during playback.

Compare the game's lane and traffic slot flags with manual travel centered, near the edge, and parked off-road. These flags alone cannot locate either boundary. Investigate traffic geometry for a local center and tangent, then compare against the reference at a curve and an overpass. Keep route choice at intersections explicit. If geometry is inaccessible, test painted-line detection as optional guidance and suppress corrections on ambiguous segments.

1. Record ordered world x/y/z samples with elapsed time, game build, coordinate frame and scale metadata. Split at teleports and gaps. Preserve raw traces in a local library with name, revision and tags. Replay by cumulative distance. Plot smoothed elevation against distance and mark gaps.
2. Show a local path preview with linked elevation cursor. Trim, reverse and move waypoints on a copy with undo. Recompute distance and grade. Flag shortcuts across unknown terrain for manual review.
3. Consider intelligent routing once a permitted road graph with direction and connectivity is verified. Test stacked roads and one-way junctions before suggesting routes.

Manual mode displays guidance. Assisted mode proposes bounded corrections. Automatic mode follows a look-ahead point on the recorded line. Match by progress, heading and height to avoid crossing onto another deck. Release assistance on deviation, ambiguity or rider override. Test a loop, overpass and broken segment offline. World points have no GPS meaning.

## Gentle smoothing · Offline comparison

Run python -B experiments/compare_lines.py local-data/switchbacks-01.json local-data/switchbacks-01-gentle.json from the repo with a new output filename. The input stays intact. The candidate follows adjacent samples in recording order, fixes the first and last two samples, keeps elevation and limits horizontal movement to 10 cm from each original sample. The same bound holds between corresponding points on the linear segments. This provides a trace comparison only. Check painted edges, lane direction and deck visually before selecting a line. [Evidence](../experiments/PHASE1.md#gentle-switchbacks-comparison)

## Capture totals

Use CyberCycle: toggle pose capture with the live HUD visible. A small Recording panel below power shows miles (two decimals) and uphill feet (whole feet) even with CET closed and no helper. CyberCycle: toggle live HUD controls visibility. A successful recorded route trial hides the panel until a new capture. Stop removes the panel. Open CET's Route library for the original totals and saved result in the same units. Both use 1609.344 m per mile and 0.3048 m per foot. Logs and route geometry retain metres. The counter starts at zero and freezes on stop. Distance sums horizontal steps from the rounded log at the recorder's usual 0.1 s cadence. Gain sums positive height differences on the helper's whole-metre grid with its five-point 1:2:3:2:1 filter and two untouched samples at each end. The trailing estimate can settle as new points arrive. There is no extra noise threshold. Identical parked positions add zero. Real XY jitter can accumulate. Missing player or mount rows are skipped. More than 0.5 s between poses or over 10 m in one step freezes the readout with a gap warning. Restart after a gap.

Stop before saving. Save capture copies the entire appended captures.txt without summary fields. Save route from latest capture reads that same file, restarting at a non-increasing timestamp. Travel must reach 12 m. The helper samples by XY distance and smooths XY. It retains a recorded return to the start for seam testing. An unresolved gap stays open. The saved status gives final XY length and positive gain from JSON path, including any closure. Compare before another request replaces the status. The stopped row keeps the original capture for comparison. An older status can refer to an earlier save.

## Route library troubleshooting

The helper must be running for save, load, refresh and lap requests. Wait for acknowledgement before issuing another command. After three seconds without a response check the launcher. The single request file can be replaced by another command. Save before starting another capture, even a brief one. A failed trace in an older session is ignored. Open paths stretched past 1.01 m by smoothing are resampled and checked before export. The 30,001-point route loader still limits course size. Active recording continues across laps. See RIDE_TELEMETRY.md for timeouts and recovery.

### Full ride after restart

If `local-data/6th-street.json` exists, the picker preselects it even when exports contains other courses. Otherwise browse for a saved JSON route. With an empty library, start Capture only and follow the [capture steps](#capture-only) before switching modes. The route stays private.

Open F7 with the helper running while parked after capture stops. Press Up from the first route, type a name (1-40 characters, start with a letter or digit, spaces become hyphens), then Enter twice to review and save. The picker refreshes automatically and highlights the saved route. R retries refresh. Saving creates a local JSON without loading it. Raw Save capture remains in CET.

If F7 reports `Invalid selector request` after a picker update, restart the route helper while parked. CET reload only updates Lua. Check the list before retrying. A gap or tight reversal is a capture validation error. Inspect the indicated location or record a fresh segment. The picker scans the current route folder, exports and local-data without descending into archives.

## Recorded seams

Save and load use the same geometry checks. The V1 loader still accepts open courses. The Infinite laps switch requires a full ride, a parked selection, explicit JSON loop.closed true and a passing seam. A plain list or truncated preview has no opt-in. The helper rejects mid-ride changes and disables laps on open selection. A preview map and an old toggle acknowledgement alone cannot establish continuity.

The prototype considers only recorded returns to the start within the last 13 samples. XYZ must agree within 1e-6 m with at least 32 segments. It compares heading over three samples, grade, changes in bearing, and the immediate join. Another nearby same-height leg disqualifies the seam. Recorded overshoot must agree with departure in travel order within 40 cm per sample. Exactly one passing candidate permits trimming the excess and resampling. Ordinary GPS-like hand placement can miss this strict gate. No snapping, endpoint drift distribution, reversal or gap connection is available. The prior 6 m builder could have shifted an otherwise smooth V1 line. Saved geometry cannot recover original alignment or prove the intended lane. Use the original trace or a fresh capture to resolve that question.

Projection searches adjacent segments modulo the unique segment count. The duplicate endpoint contributes no extra segment. Movement up to 0.75 m back can match locally without reducing credited distance. A jump over 4 m, ambiguous match or invalid heading/height can stop steering. The middle of the course arms the next crossing at least 5 m from both ends. Arriving exactly at the endpoint holds the lap until an accepted outbound step. The follower keeps the steering and load-control session across the seam. The duplicate endpoint wraps out of look-ahead, bend, grade and braking calculations.

The HUD shows current lap metres and lap length. The status suffix Total and optional ride.txt field 19 carry cumulative XY metres for workout and FIT consumers. Field 5 stays local. Route ascent repeats and altitude uses local distance. Recorder pauses and sampling gaps still split the saved ride. Lap handling never authorizes load recovery.

After an infinite-lap segment stops, loop-debug.jsonl beside the pose file holds a replacement header and up to 64 recent samples including the stop. Keep this local. Compare route hash, seam index, lap, expected local metres and candidate metres (which may extend past the seam), competing projection, XY score, Z, heading, fallback and fault. Missing matches may have null fields. Compare the stop timestamp with the last successful outbound tick. A later ride can replace this file.

The parked ON request is associated with the selected geometry in ui-lap-route.txt. Starting on a different route shows OFF. Selecting the matching verified course restores ON. Explicit OFF clears the preference. After an upgrade from an already overwritten OFF file, select the loop first and enable it once.
