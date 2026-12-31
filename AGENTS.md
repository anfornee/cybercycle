# Working agreements

- Wait for explicit Phase 1 instruction before scaffolding, installing dependencies or running probes.
- Read README.md and docs/ROADMAP.md first. Choose one observable result per experiment. Record versions, setup, expected and actual results, failure cases and cleanup under experiments/.
- Use tabs for code indentation. Keep device and game details out of physics. Exercise both simulated adapters before live integration.
- Default to read-only hardware. Follow docs/HARDWARE_INTEGRATION.md before any actuation. Never infer control support from telemetry.
- Update affected docs and roadmap evidence with each change. Append decisions to docs/DECISIONS.md and cite sources or reproducible observations in docs/RESEARCH.md. Label assumptions and questions explicitly.
- Keep private rides, credentials, game files and uncleared assets out of commits. Check redistribution rights before packaging.

## CyberCyclePose installation on this PC

- Edit the repository source `game-mod/CyberCyclePose/init.lua`.
- The installed GOG/CET file is `C:\Program Files (x86)\GOG Galaxy\Games\Cyberpunk 2077\bin\x64\plugins\cyber_engine_tweaks\mods\CyberCyclePose\init.lua`.
- For an authorized install, copy the source to that file and compare both SHA-256 hashes with `Get-FileHash`. Use the containing CyberCyclePose directory for the helper's `--mod` argument.
