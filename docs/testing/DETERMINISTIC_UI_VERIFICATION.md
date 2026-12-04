# Deterministic UI verification: engineering contract

Status: implementation in progress. This document records executable layers and outstanding verification; it is not a claim that the complete system is finished.

## Verification principle

The expected result must be derived from an explicit specification and a deterministic reference implementation independent of the Android UI implementation. The Android screenshot, frame trace, or timing trace is evidence to compare against the oracle, never the source of the oracle.

## Time model

- All animation calculations use monotonic elapsed nanoseconds.
- A test controls virtual time explicitly. No test should need `Thread.sleep` to advance logical time.
- Time is monotonic: negative advances and backwards movement are invalid.
- Animation values are functions of elapsed time, not rendered-frame count.
- Every animation declares its duration, easing curve, endpoints, and interruption/pause/resume policy.
- The first implementation provides linear and cubic ease-in-out interpolation and a virtual monotonic clock.

## Frame model

- Frame timestamps are generated using integer arithmetic from a declared refresh rate.
- The animation deadline is always included, even if it does not coincide with a nominal refresh boundary.
- Nominal budgets are derived from refresh rate: 60 Hz approximately 16.67 ms, 90 Hz approximately 11.11 ms, and 120 Hz approximately 8.33 ms.
- A later frame-trace analyzer will compare actual presentation timestamps against the declared schedule and report lateness, missed/duplicated frames, and deadline violations.

## CPU contention model

Virtual tests will model resource availability and scheduling delay as explicit inputs. A simulated CPU-availability ratio is not a claim about physical CPU utilization. Android stress tests must separately create competing workloads and record observed scheduling, frame, thermal, and memory measurements.

Initial scenario matrix:
- Baseline: no injected contention.
- Moderate contention: controlled workload targeting approximately 50% available execution capacity.
- Heavy contention: controlled workload targeting approximately 10% available execution capacity.
- UI-thread stalls: explicit injected stall durations (including stalls spanning multiple frame budgets).
- Bursty background work: repeatable work arrival and service patterns.
- Lifecycle interruption: background, foreground, process recreation, and process death/recovery.

Each scenario must declare its inputs, expected logical state, timing contract, measurement method, and failure criteria.

## Pixel oracle

The independent reference renderer currently produces a deterministic reference video and per-frame timing report for the existing widget contract. The next pixel-oracle increment will formalize the widget specification as data, generate reference bitmaps from that specification, and compare captured Android frames against them.

Comparison output must include exact mismatch count, mismatch ratio, per-channel error, maximum error, spatial regions, and artifacts. Exact comparison is preferred when the environment is controlled; tolerances must be tied to a documented source of nondeterminism and must not conceal structural differences.

Pixel equality is not sufficient by itself. Semantic assertions must independently verify content, visibility, state, widget identity, and accessibility/interaction outcomes.

## Android and device verification

Emulator tests verify Android integration under controlled configurations. Device stress tests verify measured behaviour on physical hardware. Neither substitutes for the other. Launcher-private resource IDs are not stable public contracts and must not be the sole success/failure oracle for widget placement.

## Failure taxonomy

Every failure is classified as application defect, specification/oracle defect, harness defect, emulator/device infrastructure defect, environment/resource-pressure event, or inconclusive. Missing evidence is not a pass. Preserve reproduction inputs, environment metadata, logs, actual/reference images, and frame/timing traces.

## Implemented first slice

- Pure deterministic primitives for virtual monotonic time, animation interpolation, opacity, and ideal frame timestamps.
- JVM tests for monotonicity, animation boundaries, easing, refresh-rate budgets, and frame scheduling.
- Independent Python reference renderer for the existing widget layout contract.
- A 30 fps, 12-second MP4 reference sequence with a 12-minute virtual clock progression.
- A machine-readable JSON report with each frame's playback timestamp and virtual elapsed time.
- A separate GitHub Actions workflow to render, inspect, and upload the video, preview, frames, and report without depending on the main Android workflow's cancellation behaviour.

The renderer uses a clearly declared synthetic coordinate fixture (0°, 0°, UTC), not the user's location. Sunrise/sunset are computed by a documented NOAA-style approximation. The artifact is a reference render, not Android/device capture. It does not invent sun-path animation or fading behaviour absent from the current widget.

## Remaining implementation

- Formalize the full widget geometry, typography, color, density, and asset specification.
- Add pixel comparator and structured mismatch report.
- Add virtual task scheduler and workload model; then frame-trace analysis.
- Add Android launcher integration repair and stable-contract tests.
- Add emulator stress and physical-device stress/measurement integration.

## Explicit non-acceptance

A virtual-only implementation is not completion. The final deliverable includes reproducible emulator integration and physical-device stress/measurement tests. A difficult-to-control physical condition is a measurement and test-design problem to work through, not a reason to abandon the requirement.
