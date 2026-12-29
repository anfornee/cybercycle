# MVP · One hands-free ride

Select one prepared route while mounted at its start, arm once and pedal. A stock motorcycle must stay on the intended road through left and right bends without steering, throttle taps or manual corrections. Effort controls pace. Coasting retains momentum. Stop automatically at the finish. Keep an immediate brake and emergency stop available. Keep resistance writes disabled. Defer the editor, junctions, FIT, packaging and custom art.

## Phase 1 · [Feasibility in progress](../experiments/PHASE1.md)

1. Establish whether stock QZ exposes usable effort. Record host OS, app version and settings. Follow the [research lead](RESEARCH.md) and [capture procedure](HARDWARE_INTEGRATION.md). Compare receipt intervals and transitions with QZ. Disconnect the bike while keeping QZ running. If fresh messages repeat old watts without a detectable fault, block live control. If the stream is unavailable, inspect matching source and evaluate a read-only alternative before modifying QZ.
2. Independently verify mounted pose and dismount detection. Prepare one short, clear, junction-free reference trace during developer setup. Compare [AutoDrive and recorded-path control](GAME_INTEGRATION.md) with synthetic speed targets before bike integration.
3. Demonstrate low-speed tracking, a commanded stop on a bend and a latched stop after sender loss. Record stop distance and time. Block integration if autonomous propulsion continues or steering needs rider intervention.

## Phase 2 · Integration gate

Replay the captured timing through a fake bike and fake game. Step physics independently of input arrival. Measure transition delay and stale release before choosing a timeout. Compare steady effort, coast and frozen input. Reject a feed whose delay makes stopping unreliable.

Swap in the real game with simulated effort first. Then repeat with QZ in read-only mode. Proposed pass criterion is three consecutive complete S29 runs with no road departure, collision or corrective input. Log target and actual speed, maximum lateral error and finish position. Set corridor and stopping limits from measured road clearance and braking before scoring runs.

Separately inject route loss, stale effort, blockage, pause, dismount and sender exit. While mounted and running, brake to rest within the recorded limits. On pause prevent automatic resume. On dismount clear ownership immediately. Verify brake priority and explicit rearm after recovery. Keep terrain resistance behind its own safety gate.
