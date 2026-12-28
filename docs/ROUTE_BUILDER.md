# Route builder proposal

1. Record ordered world x/y/z samples with elapsed time, game build, coordinate frame and scale metadata. Split at teleports and gaps. Preserve raw traces in a local library with name, revision and tags. Replay by cumulative distance. Plot smoothed elevation against distance and mark gaps.
2. Show a local path preview with linked elevation cursor. Trim, reverse and move waypoints on a copy with undo. Recompute distance and grade. Flag shortcuts across unknown terrain for manual review.
3. Consider intelligent routing once a permitted road graph with direction and connectivity is verified. Test stacked roads and one-way junctions before suggesting routes.

Manual mode displays guidance. Assisted mode proposes bounded corrections. Automatic mode follows a look-ahead point on the recorded line. Match by progress, heading and height to avoid crossing onto another deck. Release assistance on deviation, ambiguity or rider override. Test a loop, overpass and broken segment offline. World points have no GPS meaning.
