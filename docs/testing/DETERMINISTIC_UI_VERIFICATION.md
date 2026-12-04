# Deterministic UI verification: engineering contract

Status: initial implementation in progress. This document defines the first executable slice; it is not a claim that the complete verification system is finished.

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

The independent reference renderer will consume a versioned screen/widget specification: canvas size, density, insets, geometry, colors, alpha, text, font assumptions, icon assets, and state. It will generate expected images before emulator execution. Comparison output will include exact mismatch count, mismatch ratio, per-channel error, maximum error, region summaries, and artifacts. Exact comparison is preferred when the environment is controlled; tolerances must be tied to a documented source of nondeterminism and must not conceal structural differences.

Pixel equality is not sufficient by itself. Semantic assertions must independently verify content, visibility, state, widget identity, and accessibility/interaction outcomes.

## Android and device verification

Emulator tests verify Android integration under controlled configurations. Device stress tests verify measured behaviour on physical hardware. Neither substitutes for the other. Launcher-private resource IDs are not stable public contracts and must not be the sole success/failure oracle for widget placement.

## Failure taxonomy

Every failure is classified as application defect, specification/oracle defect, harness defect, emulator/device infrastructure defect, environment/resource-pressure event, or inconclusive. Missing evidence is not a pass. Preserve reproduction inputs, environment metadata, logs, actual/reference images, and frame/timing traces.

## First implementation slice

- Add pure deterministic primitives for virtual monotonic time, animation interpolation, opacity, and ideal frame timestamps.
- Unit-test boundary conditions and common refresh rates.
- Next: virtual task scheduler and workload model; then frame-trace analysis; then independent pixel renderer/comparator; then Android and physical-device stress integration.

## Explicit non-acceptance

A virtual-only implementation is not completion. The final deliverable includes reproducible emulator integration and physical-device stress/measurement tests. A difficult-to-control physical condition is a measurement and test-design problem to work through, not a reason to abandon the requirement.
