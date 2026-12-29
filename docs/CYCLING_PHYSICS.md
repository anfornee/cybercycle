# Proposed longitudinal model

Use SI units. Let m include bike and rider, v be forward speed, g gravitational acceleration, θ signed slope angle and P valid rider watts. Start with still air.

- Grade fraction is rise divided by horizontal run. θ = atan(grade).
- Drive force = efficiency × P / max(v, launch speed), capped to bound starting acceleration.
- Opposing force = m g sin(θ) + Crr m g cos(θ) + ½ ρ CdA v² + brake force.
- Advance v by fixed time step × net force / m, clamping at zero. Integrate distance from average speed.

Zero watts allows momentum and downhill acceleration. Invalid effort triggers the session watchdog. Cap catch-up after pauses. Keep modeled distance separate from game displacement during collisions. Determine whether the game can track a target without applying drag twice.

Calibrate mass, launch threshold, drag area, air density, rolling coefficient and drivetrain efficiency later. Check level coast decay, uphill slowdown, downhill sign, finite launch and convergence at half step size. Device resistance mapping belongs in the hardware adapter.

## Solo flat-road comparison

Keep aerodynamic drag independent of nearby vehicles and riders. Identical effort and terrain must yield identical modeled speed with or without traffic.

Owner-reported Zwift reference with no drafting: 165–170 W at 18–19 mph and 190–200 W at 20–21 mph. Compare settled simulated speed at both efforts with the same rider and bike configuration. These approximate ranges are a sanity check. Bike mass, posture and power accuracy remain unknown.
