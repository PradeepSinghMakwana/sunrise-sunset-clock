package com.sunrisesunset.clock.verification

/**
 * A deterministic, monotonic clock for tests. Time advances only when the test
 * explicitly advances it; production wall-clock and scheduler timing are not used.
 */
class VirtualMonotonicClock(initialNanos: Long = 0L) {
    var nowNanos: Long = initialNanos
        private set

    init {
        require(initialNanos >= 0L) { "initialNanos must not be negative" }
    }

    fun advanceBy(deltaNanos: Long): Long {
        require(deltaNanos >= 0L) { "Virtual monotonic time cannot move backwards" }
        nowNanos = Math.addExact(nowNanos, deltaNanos)
        return nowNanos
    }

    fun advanceTo(targetNanos: Long): Long {
        require(targetNanos >= nowNanos) { "Virtual monotonic time cannot move backwards" }
        nowNanos = targetNanos
        return nowNanos
    }
}

enum class Easing {
    LINEAR,
    EASE_IN_OUT_CUBIC;

    fun transform(fraction: Double): Double {
        val t = fraction.coerceIn(0.0, 1.0)
        return when (this) {
            LINEAR -> t
            EASE_IN_OUT_CUBIC -> if (t < HALF) {
                FOUR * t * t * t
            } else {
                1.0 - Math.pow(-TWO * t + TWO, THREE) / TWO
            }
        }
    }

    private companion object {
        const val HALF = 0.5
        const val TWO = 2.0
        const val THREE = 3.0
        const val FOUR = 4.0
    }
}

/**
 * Pure mathematical animation contract. Samples are functions of elapsed
 * monotonic time, not the number of frames Android happened to render.
 */
data class AnimationTimeline(
    val durationNanos: Long,
    val easing: Easing = Easing.LINEAR
) {
    init {
        require(durationNanos > 0L) { "Animation duration must be positive" }
    }

    fun fractionAt(elapsedNanos: Long): Double {
        require(elapsedNanos >= 0L) { "Elapsed time must not be negative" }
        return (elapsedNanos.toDouble() / durationNanos.toDouble()).coerceIn(0.0, 1.0)
    }

    fun valueAt(
        elapsedNanos: Long,
        from: Double,
        to: Double
    ): Double {
        require(from.isFinite() && to.isFinite()) { "Animation endpoints must be finite" }
        val progress = easing.transform(fractionAt(elapsedNanos))
        return from + (to - from) * progress
    }

    fun opacityAt(elapsedNanos: Long): Double = valueAt(elapsedNanos, 1.0, 0.0)
}

/**
 * Generates ideal presentation timestamps for a fixed refresh rate.
 * Integer arithmetic avoids cumulative floating-point frame-period drift.
 * The final animation deadline is included even when it is not on a frame boundary.
 */
object FrameTimeline {
    private const val NANOS_PER_SECOND = 1_000_000_000L

    fun timestamps(durationNanos: Long, framesPerSecond: Int): List<Long> {
        require(durationNanos >= 0L) { "Duration must not be negative" }
        require(framesPerSecond > 0) { "Frame rate must be positive" }

        val result = ArrayList<Long>()
        var frameIndex = 0L
        while (true) {
            val timestamp = Math.multiplyExact(frameIndex, NANOS_PER_SECOND) / framesPerSecond
            if (timestamp > durationNanos) break
            result += timestamp
            frameIndex = Math.addExact(frameIndex, 1L)
        }
        if (result.lastOrNull() != durationNanos) result += durationNanos
        return result
    }

    fun nominalFrameBudgetNanos(framesPerSecond: Int): Long {
        require(framesPerSecond > 0) { "Frame rate must be positive" }
        return NANOS_PER_SECOND / framesPerSecond
    }
}
