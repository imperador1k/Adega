package pt.adega.mobile.domain

import kotlin.math.abs

/** Transforma o deslocamento vertical (dp) em passos de scroll, sem guardar gestos antigos. */
class ScrollAccumulator(private val stepDp: Double = 24.0) {
    init { require(stepDp.isFinite() && stepDp > 0) }
    private var remainder = 0.0
    fun add(deltaDp: Double): Int {
        if (!deltaDp.isFinite()) return 0
        // Movimento dos dedos para cima: página desce (X11 button 5).
        remainder = (remainder + deltaDp).coerceIn(-stepDp * 10, stepDp * 10)
        if (abs(remainder) < stepDp) return 0
        val steps = (remainder / stepDp).toInt().coerceIn(-10, 10)
        remainder -= steps * stepDp
        return steps
    }
    fun clear() { remainder = 0.0 }
}
