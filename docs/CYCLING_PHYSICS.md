# Proposed longitudinal model

Use SI units. Let m include bike and rider, v be forward speed, g gravitational acceleration, θ signed slope angle and P valid rider watts. Start with still air.

- Grade fraction is rise divided by horizontal run. θ = atan(grade).
- Drive force = efficiency × P / max(v, launch speed), capped to bound starting acceleration.
- Opposing force = m g sin(θ) + Crr m g cos(θ) + ½ ρ CdA v² + brake force.
- Advance v by fixed time step × net force / m, clamping at zero. Integrate distance from average speed.

Zero watts allows momentum and downhill acceleration. Invalid effort triggers the session watchdog. Cap catch-up after pauses. Keep modeled distance separate from game displacement during collisions. Determine whether the game can track a target without applying drag twice.

Calibrate mass, launch threshold, drag area, air density, rolling coefficient and drivetrain efficiency later. Check level coast decay, uphill slowdown, downhill sign, finite launch and convergence at half step size. Device resistance mapping belongs in the hardware adapter.
