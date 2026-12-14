package pt.adega.mobile.domain

import kotlin.math.abs
import kotlin.math.roundToInt

sealed interface PointerCommand {
    data class Move(val dx: Int, val dy: Int) : PointerCommand
    object Tap : PointerCommand
}

/** Bounded, deliberately lossy queue for a local development touchpad. Main thread only. */
class PointerBuffer {
    private var dx = 0.0
    private var dy = 0.0
    private var tap = false
    val pending: Boolean get() = abs(dx) >= 1.0 || abs(dy) >= 1.0 || tap

    fun move(x: Double, y: Double) {
        if (tap || !x.isFinite() || !y.isFinite()) return
        dx = (dx + x).coerceIn(-200.0, 200.0)
        dy = (dy + y).coerceIn(-200.0, 200.0)
    }
    fun tap() { tap = true }
    fun take(): PointerCommand? {
        if (abs(dx) >= 1.0 || abs(dy) >= 1.0) {
            val x = dx.roundToInt()
            val y = dy.roundToInt()
            dx -= x
            dy -= y
            return PointerCommand.Move(x, y)
        }
        if (tap) {
            clear()
            return PointerCommand.Tap
        }
        return null
    }
    fun clear() { dx = 0.0; dy = 0.0; tap = false }
}
