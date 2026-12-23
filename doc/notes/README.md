# Bench notes

Working notes from past sessions. Each describes the bench on its date, so
check it against the current configs before relying on a number.

- [DAQC2 UART-to-analog project](daqc2-uart-dac-project.md) — EFM8 reflash plan, protocol, flashing route, PC sender benchmarks
- [OptiPlex sushi serial quirks](optiplex-sushi-serial-port-quirks.md) — ttyS0 IRQ permanently dead, direct-register access is the fast path; SB disabled
- [Parallel card + DAC81404 plan](parallel-card-dac81404-plan.md) — PEX1P2/AX99100 → BP-DAC81404EVM: **WORKING 2026-07-29, DAC outputs voltage**; as-built wiring, LDAC/CLR/RST on 10k pull-ups, restrap option dropped
- [Pico parallel→SPI DAC bridge](pico-parallel-to-spi-dac-bridge.md) — DB25 → RP2350 PIO → SPI → DAC81404; off the critical path now that the direct bit-bang works, 5 V caveat, researched dead ends
- [Steering + fit_com session, 2026-08-12](steering-fit-com-session-2026-08-12.md) — current camera/tracker parameters, automatic pre-centering behavior, gain/delay values, and the latest one-minute open/closed results
- [Steering, pulsed COM, and frame-gap session, 2026-08-13](steering-pulsed-session-2026-08-13.md) — **current/superseding record** for the 384x384/471 Hz thresholded-COM setup, measured 100 Hz/80%, 1000 Hz/20%, and 1 Hz/20% results, 512-tap NLMS behavior, and frame-gap diagnosis
- [Registration COM validation, 2026-08-13](registration-com-validation-2026-08-13.md) — ROI/beam-agnostic registration tracker changes, real-frame injected-motion and cycle-consistency tests across 16 captures, final RMS sweep, and predictive-controller ceiling
- [Registration COM runtime and A/B comparison, 2026-08-13](registration-com-runtime-ab-2026-08-13.md) — optimized steady-state timing, replay comparison against ordinary COM, and the remaining live-delay validation requirement
