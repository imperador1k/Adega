package pt.adega.mobile.domain

import kotlin.math.abs
import kotlin.math.roundToInt

sealed interface PointerCommand {
    data class Move(val dx: Int, val dy: Int) : PointerCommand
    data class Scroll(val steps: Int) : PointerCommand
    object Tap : PointerCommand
}

/** Bounded, deliberately lossy queue for a local development touchpad. Main thread only. */
class PointerBuffer {
    private var dx = 0.0
    private var dy = 0.0
    private var tap = false
    private var scroll = 0
    val pending: Boolean get() = abs(dx) >= 1.0 || abs(dy) >= 1.0 || tap || scroll != 0

    fun move(x: Double, y: Double) {
        if (tap || scroll != 0 || !x.isFinite() || !y.isFinite()) return
        dx = (dx + x).coerceIn(-200.0, 200.0)
        dy = (dy + y).coerceIn(-200.0, 200.0)
    }
    fun tap() { if (scroll == 0) tap = true }
    fun scroll(steps: Int) {
        if (tap) return
        scroll = (scroll.toLong() + steps).coerceIn(-10L, 10L).toInt()
    }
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
        if (scroll != 0) {
            val result = PointerCommand.Scroll(scroll)
            clear()
            return result
        }
        return null
    }
    fun clear() { dx = 0.0; dy = 0.0; tap = false; scroll = 0 }
}
