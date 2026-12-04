package com.sunrisesunset.clock

import com.sunrisesunset.clock.verification.AnimationTimeline
import com.sunrisesunset.clock.verification.Easing
import com.sunrisesunset.clock.verification.FrameTimeline
import com.sunrisesunset.clock.verification.VirtualMonotonicClock
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class DeterministicTimelineTest {
    @Test
    fun virtualClockAdvancesOnlyWhenExplicitlyCommanded() {
        val clock = VirtualMonotonicClock()
        assertEquals(0L, clock.nowNanos)
        assertEquals(250_000_000L, clock.advanceBy(250_000_000L))
        assertEquals(1_000_000_000L, clock.advanceTo(1_000_000_000L))
    }

    @Test
    fun virtualClockRejectsBackwardsTimeAndNegativeAdvances() {
        val clock = VirtualMonotonicClock(10L)
        assertThrows(IllegalArgumentException::class.java) { clock.advanceBy(-1L) }
        assertThrows(IllegalArgumentException::class.java) { clock.advanceTo(9L) }
    }

    @Test
    fun linearFadeIsCalculatedFromElapsedTimeRatherThanRenderedFrameCount() {
        val fade = AnimationTimeline(durationNanos = 1_000_000_000L)
        assertEquals(1.0, fade.opacityAt(0L), 0.0)
        assertEquals(0.75, fade.opacityAt(250_000_000L), 0.0)
        assertEquals(0.5, fade.opacityAt(500_000_000L), 0.0)
        assertEquals(0.0, fade.opacityAt(1_000_000_000L), 0.0)
        assertEquals(0.0, fade.opacityAt(2_000_000_000L), 0.0)
    }

    @Test
    fun animationClampsBeforeStartAndAfterDeadline() {
        val animation = AnimationTimeline(100L)
        assertEquals(0.0, animation.valueAt(0L, 0.0, 10.0), 0.0)
        assertEquals(10.0, animation.valueAt(100L, 0.0, 10.0), 0.0)
        assertEquals(10.0, animation.valueAt(101L, 0.0, 10.0), 0.0)
    }

    @Test
    fun cubicEaseInOutHasExpectedEndpointsAndMidpoint() {
        val animation = AnimationTimeline(1_000L, Easing.EASE_IN_OUT_CUBIC)
        assertEquals(0.0, animation.valueAt(0L, 0.0, 1.0), 0.0)
        assertEquals(0.5, animation.valueAt(500L, 0.0, 1.0), 0.0)
        assertEquals(1.0, animation.valueAt(1_000L, 0.0, 1.0), 0.0)
    }

    @Test
    fun frameBudgetsMatchCommonRefreshRates() {
        assertEquals(16_666_666L, FrameTimeline.nominalFrameBudgetNanos(60))
        assertEquals(11_111_111L, FrameTimeline.nominalFrameBudgetNanos(90))
        assertEquals(8_333_333L, FrameTimeline.nominalFrameBudgetNanos(120))
    }

    @Test
    fun frameScheduleIncludesExactAnimationDeadlineWithoutCumulativeDrift() {
        val frames = FrameTimeline.timestamps(50_000_000L, 60)
        assertEquals(listOf(0L, 16_666_666L, 33_333_333L, 50_000_000L), frames)
        assertEquals(frames.distinct(), frames)
        assertFalse(frames.zipWithNext().any { (a, b) -> b <= a })
    }

    @Test
    fun frameScheduleValidatesInputs() {
        assertThrows(IllegalArgumentException::class.java) {
            FrameTimeline.timestamps(-1L, 60)
        }
        assertThrows(IllegalArgumentException::class.java) {
            FrameTimeline.timestamps(1L, 0)
        }
    }
}
