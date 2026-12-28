# S29 through QZ

**Reported** — Zwift works via QZ. **Unknown** — QZ host OS, build, settings, exposed transport, concurrent clients, channel sources, write semantics and firmware behavior.

## First proposed probe

Record versions and current pairing topology. Inspect matching QZ documentation or source for a supported read path. With Zwift closed, use a read-only observer if available. Capture idle, two comfortable effort levels, coast and link loss. Compare timestamps and values with QZ. Record missing fields, update intervals, repeats, units and whether watts are measured or estimated. Check whether subscription itself acquires control. Stop if read access requires unverified writes.

## Resistance gate

All limits are unset and writes disabled initially. Require documented device range, units, direction, step size, command rate, timeout, local override and a tested way to unload. Check the exact model manual and QZ build before live testing. A reported resistance value alone proves no write capability.

- Require explicit rider arming, a single controller and reachable physical stop. Verify independent physical stop and loss behavior under manufacturer-approved test conditions before riding under software control.
- Intersect device limits with a conservative rider range. Bound change per second and update frequency. Reject invalid values and stale grade. Start at verified low load. Compare requested and observed response and latch faults on disagreement.
- Derive finite freshness deadlines from measured timing and validate them against the maximum acceptable response delay. Track each signal separately. Missing heart rate can blank the display. Lost effort, game state or control feedback disarms the session.
- On stop, pause, fault or disconnect, cancel queued writes and release vehicle input. Request verified safe load only while the link is healthy and the operation is supported. Treat lost acknowledgement as unknown load. Alert the rider to use physical controls. Require manual rearm after recovery.

Test frozen data, command rejection, process crash, radio loss and stuck load with simulation first. Block live terrain mode if independent recovery cannot be established.
