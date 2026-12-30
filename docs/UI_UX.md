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
