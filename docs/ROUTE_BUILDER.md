# Route builder proposal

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
