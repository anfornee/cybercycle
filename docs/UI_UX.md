# Rider experience

In the original hotel trial, the top-center guide shows a fixed cyan line and a moving amber caret for the motorcycle. Center the caret under the line. The text states which side the line is on and where the bike is pointing. The display clamps at three units on either side. The line is the recorded straight's endpoint chord. It cannot detect lane markings or traffic.

Show bike and game status, signal age, simulation state and effort source. Enable hands-free start only when mounted and aligned at the selected route start. Show steering ownership and stop status. Make terrain control a separate opt-in after validation.

During a ride show watts, cadence, speed with source, optional heart rate, elapsed time and grade in a compact high-contrast HUD. Show assistance mode and physical load status. Use text and shape alongside color. Keep route editing on the desktop while stopped.

Keep stop available from desktop and a tested shortcut during game focus. A fault should identify the lost signal, display unknown load when appropriate and direct the rider to physical controls. Test readability at riding distance, focus loss and deliberate rearm. End with a local ride summary and export action.


## First rider HUD preview

The rider will supply a Tour de Night City screenshot in the UI session. Study its placement, information hierarchy and legibility over moving scenery. Use original CyberCycle artwork and typography. Keep the reference outside Git. See the [reference review](TOUR_DE_NIGHT_CITY_REVIEW.md#rights).

Start with the existing CET guide in game-mod/CyberCyclePose/init.lua and the status text written by experiments/route_trial.py. Keep the road ahead visible. Make it easy to answer three questions while pedaling:

- How hard am I working? Show power and cadence from QZ when available.
- How fast am I going into this turn? Show actual motorcycle speed and the bend target in mph. Keep trainer wheel speed separate.
- Who is in control? Distinguish steering assistance, brake input, resistance disarm and lost telemetry. A calculated load or successful command reply cannot establish the physical level.

Use synthetic data first. Compare the [successful descent](../experiments/PHASE1.md#switchbacks-finish-and-moving-retry) at about 20 mph approaching a 17 mph turn with a second frame where power is still arriving but resistance is disarmed. Verify that the rider can distinguish those states at riding distance. Check a stale feed with missing values separately. Mark simulated values in the preview. Keep the helper off and avoid hardware, game installation and control changes for this design pass.

## Live climb HUD

Copy [CyberCycleHUD](../game-mod/CyberCycleHUD/init.lua) into the CET mods directory as CyberCycleHUD/init.lua alongside CyberCyclePose. Reload all mods while parked before starting capture. Bind **CyberCycle: toggle live HUD** to hide or show the panels. The simulated preview was retired.

Start one [route helper](HARDWARE_INTEGRATION.md#local-ride-profile) with its unbuffered stdout redirected to a fresh private log. From the repository root, use the same sampled route, QZ endpoint and helper process ID. Set $hudDir to the installed CyberCycleHUD folder.

~~~powershell
python -B -u experiments/climb_hud.py $helperLog $modDir "$hudDir/ride.txt" $dirconUrl $helperPid $route
~~~

Append --enable-resistance to the observer only when the helper was explicitly armed. The observer subscribes to QZ read-only and exits with the helper. ARMED comes from launch settings and logged faults. LAST SENT shows the request. Confirm physical load on the bike. Compare RPM against QZ before toggling the route. A stationary QZ stream can remain fresh after the bike disconnects.

The observer replaces ride.txt with 18 space-separated fields. The HUD accepts legacy 11-field rows with blank stats. A frozen sequence clears after 0.65 seconds. Keep logs, captures and ride.txt private. Remove ride.txt after shutdown.

| Reading | Source |
| --- | --- |
| MPH, grade, miles | Motorcycle speed along the route, effective grade and route progress |
| W/kg, average, KCAL~ | Watts divided by 90.7 kg, time-weighted watts and estimated kcal at one per mechanical kJ |
| NP W | Fourth root of the mean fourth power of rolling 30-second power averages, updated each second |
| TSS | Blank until FTP is configured |
| UP FT | Positive elevation changes along the sampled route since joining |

A stationary zero counts during an active climb. Missing power or an explicit stop breaks the rolling window. For position gaps under 0.55 s only workout accounting retains the previous position while fresh power continues. See the [replay](../experiments/PHASE1.md#normalized-power-replay).

## Parked Ride History
Open CET while parked to browse newest first, including with only the Python
history bridge running. Select a row to inspect the file and missing readings.
Read the estimated timestamp and confirm before reconstructing older rides.
Only an upload button starts transfer. The result shows the local file and
Tudo URL or a retry action. See RIDE_TELEMETRY.md for setup.

### HUD telemetry gaps

The CET HUD retains speed, route position and grade for up to 450 ms during short status gaps. Power, RPM and resistance state always follow the latest feed. A route or resistance state change clears the display cache.
