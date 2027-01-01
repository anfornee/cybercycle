# Local ride records

Proposed session header includes schema version, start UTC, source versions, calibration and route revision. Store elapsed monotonic time, sequence, source and quality for each observation. Preserve source units alongside normalized power (W), cadence (rpm), speed (m/s) and heart rate (bpm). Distinguish missing, stale, estimated and valid zero.

Keep bike speed, modeled speed, actual game speed, game pose, grade, requested load and observed load distinct. Record pause, dropout, override and stop events. Append locally with recoverable checkpoints. Mark interrupted rides incomplete and test recovery after a truncated final record.

Plan FIT export after checking SDK terms and field semantics. Use modeled distance for virtual rides, disclose the source and omit unavailable measurements. Keep geographic and virtual tracks distinct. See the Night City virtual GPS convention below. Validate timing, laps, totals and gaps with an independent reader. Verify Tudo import expectations before offering opt-in transfer. Keep local originals on failure.

## Local FIT pilot

From the repository root install the optional Garmin encoder with python -m pip install garmin-fit-sdk==21.225.0. Review the [Garmin SDK terms](https://developer.garmin.com/fit/overview/) before use. The independent tests also use fitdecode==0.11.0. With the game closed, update both CyberCyclePose Lua files and CyberCycleRoutes.reds together using the [popup setup](ROUTE_BUILDER.md#installation). Restart the game fully for keyboard input. CET reload alone only refreshes Lua. Keep the live HUD observer running as described in [UI setup](UI_UX.md#live-climb-hud).

~~~powershell
python -B -u experiments/ride_fit.py --pose $modDir --hud $hudDir --route $route
~~~

Use one recorder and the identical sampled JSON route as the helper. Start it before toggling the ride. Live steering and a fresh HUD row start one-second recording. The recorder observes local files. Its history worker can upload on request. For an early finish, toggle off and park. Resume before saving to keep the same ride. Completion opens Save Ride once parked. After saving, the next ride gets a new journal. Save before switching routes or sessions.

Private journals and FIT files stay in local-data/rides. After interruption, run python -B experiments/ride_fit.py --recover PATH_TO_JSONL with a complete journal. Retain the original on errors. Confirm recovery in History for an interrupted final line. Use a fresh recorder for a different route. Stop the recorder with Ctrl+C when parked.

The FIT represents virtual cycling. Distance uses positive sampled route progress from the first recorded sample, altitude uses route height, speed uses the HUD motorcycle reading. Grade is effective grade. QZ supplies power and RPM. Omit unavailable metrics and physical load. See virtual coordinates below. Gaps over two seconds split timer segments. Local save needs no account. Manual Tudo upload uses the existing signed-in Rides page. Direct transfer uses the paired importer below.

The finish panel restores the latest save from private local-data/rides/last-finish.txt on helper startup. It checks the FIT and receipt locally. A timeout or interrupted upload leaves Tudo acceptance unconfirmed. Check the paired account before explicitly retrying with the same FIT. Restarting never resends the request. History retains earlier rides.

## Night City virtual GPS

Keep a single FIT file. Identify CyberCycle by FILE_ID product_name CyberCycle and SESSION cycling / virtual_activity. Use the captured in-game pose for the recorded path, including any deviation. If the pose is missing or stale, omit that position. Existing coordinate-free journals remain readable. Sharing FIT now shares the virtual route.

Use [Navigator game conversion](https://github.com/ceepu45/nightcitynavigator/blob/main/src/gameinterface.rs) with Web Mercator radius 6378137 m. In radians longitude = x/R and latitude = atan(sinh(y/R)). Multiply by 2^31/pi and round for FIT semicircles. No origin offset or snapping. Older experimental ocean-origin files are incompatible with this projection. Treat positions as virtual when deriving weather, local time or outdoor history.

### Light Tudo integration proposal

Keep the signed-in FIT importer, original and samples. At map-open time, use the existing decode in lib/rides/route.ts to return the route and a map choice together. Check fileIdMesgs productName and sessionMesgs subSport (virtualActivity in JS). Skip generic GPS detection. A plain virtual activity may come from another platform. No extra sidecar, image, map download at import or ride database migration is necessary for this display. A badge in the history list could use one optional summary field later.

Use the existing RideRouteSection, RideRouteMap and MapLibre styles prop for a Night City raster source (256 px XYZ, native zoom 11�19). Preserve route cursor and power chart. Default to a dark style for Night City, with original colors available. Fall back to the tile-free route if offline. Keep attribution visible. Confirm tile service permission and traffic limits before shipping. Third-party tile requests disclose the viewed area. See [Navigator licensing](https://nightcitynavigator.com/copyright).

## Ride History and explicit Tudo import

With the game closed, update both CyberCyclePose Lua files and CyberCycleRoutes.reds together using the [popup setup](ROUTE_BUILDER.md#installation). Restart the game fully for keyboard input. CET reload alone only refreshes Lua. Run the recorder
command above from the CyberCycle root. It includes the background history
worker. For browsing alone stop the recorder and run
`python -B experiments/ride_fit.py --history --pose $modDir`. Use one bridge.
The standalone command needs only the CET mod directory. No route, controller,
helper, HUD, bike or account is required to browse. Open Save Ride while parked with CET closed. Press F8 or double-click the left stick while mounted within 450 ms. The right stick still opens the route finder.

- Use up/down to choose. Highlight Ride name and type directly. Shift capitalizes, Backspace deletes, Enter accepts the draft and Esc restores the previous name. Saving requires a separate confirmation. On the controller, left/right changes character, A adds and LB removes. Start with a letter or number and use up to 40 ASCII letters, digits, spaces or hyphens. Blank uses the generated ride ID. The private .name label appears in History and the result. Journal, FIT and receipt keep the same file stem. Tudo receives the original FIT bytes.
- Choose local save to close the journal and verify a FIT offline. Only the Tudo choice requests transfer. A confirms the displayed choice. B cancels the question or exits. Closing after confirmation leaves the job running.
- In Ride History choose by date and name, then verify or recover locally before retrying. Allow eight seconds for refresh. Review interrupted or reconstructed samples before accepting. For an uncertain upload check the paired account before confirming a retry. Preserve the original FIT. Receipt mismatch blocks transfer.
- If the helper stops responding, restart it and reopen Save Ride. The helper checks local evidence and drops queued transfers. If a capture was interrupted before a request, find its journal in History. CET retains read-only details.

Keep the private folder and receipt together. Re-uploading identical bytes to the
same user returns the same direct import. Manual uploads use separate IDs.

Pair using Tudo docs/rides.md. Put the single token line in
`$HOME/.cybercycle/import.key` outside CET and the repo (ASCII, private user
permissions). Set `$env:TUDO_URL` to your Tudo HTTPS origin in the bridge shell.
For an isolated development server use http://127.0.0.1:3000. No redirects.
Revoke on the server and remove the local key to disconnect.

Older files in local-data and exports are local evidence. Each dated snapshot
can repeat earlier trials. Only the final trial or final pose block is recovered.
For relative clocks the estimate uses original last-write time minus elapsed
span, checked against the dated launch name when available. Helper ticks are
relative to the first reading. Check file time before confirming reconstruction.
File copying, delayed flushing and game pauses can shift the estimate.
Select one source for a session. Route results retain progress and available
watts, helper journals retain recorded sensors, pose files retain measured
virtual positions. Separate recordings may overlap and have different clocks.
Recovery keeps the last observation per rounded second and omits missing
channels. Sparse or ambiguous recordings can remain summary only. No automatic
reconstruction or upload. Keep FIT, sidecars and raw recordings private.

## Hosted verification

The deployed endpoint rejected an anonymous request and accepted the paired
credential. Explicit Night City upload returned one ride with 83 samples and
an identical original. Every timestamp and power value matched. All 83 records
lacked cadence at source. A missing value on both sides verifies omission only.
For the next ride count actual RPM readings before comparing values.
Pairing persists across Google CLI sign-outs. Start the recorder in a fresh
terminal after setting TUDO_URL at user scope.

## Climb 1419 verification

The rider stopped early and chose Save & upload to Tudo in CET. Readback
found one matching ID and a byte-identical original. All 85 stored samples
matched the FIT on time, power and cadence. The journal recorded 213 m and
71 positive RPM samples with a peak of 94 RPM.

Start the desktop launcher with the route you intend to ride. A route switch
can disarm resistance. Park and restart the helper to rearm. The observer
reads both status formats and publishes ride-route.txt alongside ride.txt.
The route panel shows the sampled point index and remaining distance. The
450 ms display hold applies only to speed, progress and grade. The recorder
continues to use the raw 18-field feed. Missing gear, heart rate, workout
targets and threshold-dependent scores stay blank.

A mocked CET replay held the displayed checkpoint and grade at 100 and 350 ms
of missing position, then cleared both by 500 ms. A resistance state change
cleared the hold immediately. Missing watts still triggered the stale warning.

## Long sessions and multi-capture recovery

Start and stop with the capture toggle. Start the helper before riding. The CET recorder appends batches of 256 poses to captures.txt with the original elapsed clock. Drive and event diagnostics flush alongside them. Stopping closes the tail. A crash can lose the pending batch and filesystem caches. Avoid saving a route from an unfinished batch. The HUD retains five metre heights and the helper keeps the latest 36,000 steering decisions for diagnostics. The FIT journal is separate and appends every second. A pause or realignment on the same route resumes the journal with a new segment. Explicit save or changing route ends that identity. Retain the journal and use History for interrupted tails. FIT encoding and verification still use memory proportional to saved seconds.

The steering helper renews its 30-minute inactivity deadline on 10 m progress and CET renews on motion at 0.5 m/s. Focus, overrides, clock gaps, stale telemetry, helper silence and course completion still stop steering. The recorder can continue after steering stops. Update both the repo helper used by the launcher and the installed pose mod before live use.

For offline repair, pass experiments.ride_fit.combine chronological lists of integer UTC-second rows with cumulative metres per capture and a UTC-keyed backup of watts and cadence. Screen alignment and warps first. Earlier tracks win overlaps. Clock resets within one input are rejected. Missing seconds and boundaries break distance and climbing. A bike-only second has no position and adds no timer interval. Use export on a fresh JSONL and verify before using History. Preserve the FIT and receipt together. A validated .name sidecar supplies the multipart filename. Tudo keys retries by exact content.

For complete one-second power including zeros the session uses each reading until the next tick, excluding the final endpoint. Work in joules divided by 4184 and 0.24 gives estimated kcal at assumed 24% gross efficiency. A missing watt reading suppresses that estimate. No power integration across unknown intervals.
