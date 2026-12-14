package pt.adega.mobile.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.domain.ScrollAccumulator
import kotlin.math.roundToInt

@Composable
fun PrecisionTouchpad(state: MobileState, model: AdegaViewModel, modifier: Modifier = Modifier, sensitivity: Float = 1.75f) {
    val currentSensitivity by rememberUpdatedState(sensitivity)
    val generation = state.control?.controller?.generation
    val enabled = state.canTrackPointer
    val shape = RoundedCornerShape(20.dp)
    // Pending motion must not cross a tab change or lease generation.
    DisposableEffect(model, generation, enabled) {
        onDispose { model.cancelPointer() }
    }
    Box(
        modifier.fillMaxWidth().clip(shape)
            .background(Color(0xFF252A24))
            .border(1.dp, if (enabled) Color(0xFFE5C498) else Color(0xFF494E46), shape)
            .pointerInput(enabled, generation, model) {
                if (!enabled) return@pointerInput
                awaitEachGesture {
                    val down = awaitFirstDown(requireUnconsumed = true)
                    down.consume()
                    val origin = down.position
                    val downTime = down.uptimeMillis
                    var moving = false
                    var multi = false
                    var cancelled = false
                    var scrollIds: Set<androidx.compose.ui.input.pointer.PointerId>? = null
                    val scroll = ScrollAccumulator()
                    do {
                        val event = awaitPointerEvent()
                        val pressed = event.changes.filter { it.pressed }
                        val change = event.changes.firstOrNull { it.id == down.id }
                        if (event.changes.any { it.isConsumed }) cancelled = true
                        if (pressed.size > 2) cancelled = true
                        if (pressed.size >= 2 && !multi) {
                            multi = true
                            // Não permitir que um toque ou movimento antigo atravesse a transição.
                            // Keep earlier input in order; no click is emitted for this gesture.
                        }
                        if (!cancelled && multi) {
                            if (pressed.size == 2) {
                                val ids = pressed.map { it.id }.toSet()
                                if (ids == scrollIds && pressed.all { it.previousPressed }) {
                                    val delta = pressed.sumOf { (it.position.y - it.previousPosition.y).toDouble() } / 2.0 / density
                                    val steps = scroll.add(delta)
                                    if (steps != 0) model.pointerScroll(steps)
                                } else scroll.clear()
                                scrollIds = ids
                            } else {
                                // Depois de levantar um dedo, não voltar a mover nem clicar até ao fim do gesto.
                                scroll.clear()
                                scrollIds = null
                            }
                        } else if (!cancelled && change != null) {
                            val displacement = change.position - origin
                            if (!moving && displacement.getDistance() >= viewConfiguration.touchSlop) {
                                moving = true
                                if (change.pressed) model.pointerMove((displacement.x / density * currentSensitivity).toDouble(), (displacement.y / density * currentSensitivity).toDouble())
                            } else if (moving && change.pressed) {
                                val delta = change.position - change.previousPosition
                                model.pointerMove((delta.x / density * currentSensitivity).toDouble(), (delta.y / density * currentSensitivity).toDouble())
                            }
                            if (!change.pressed && !moving) {
                                val duration = change.uptimeMillis - downTime
                                if (duration <= 300L) model.pointerTap()
                                else if (duration >= 500L) model.pointerTap(right = true)
                            }
                        }
                        // A cancelled gesture emits no additional input.
                        event.changes.forEach { it.consume() }
                    } while (event.changes.any { it.pressed })
                }
            },
        contentAlignment = Alignment.Center
    ) {
        Canvas(Modifier.matchParentSize().padding(12.dp)) {
            val spacing = 18.dp.toPx()
            var x = spacing / 2
            while (x < size.width) {
                var y = spacing / 2
                while (y < size.height) {
                    drawCircle(Color(0xFF50594D), radius = 1.dp.toPx(), center = Offset(x, y))
                    y += spacing
                }
                x += spacing
            }
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("TOUCHPAD", color = Color(0xFFE5C498), style = MaterialTheme.typography.titleMedium)
            Text(if (enabled) "Toca · Desliza · Pressiona para clique direito" else "Assume o comando para utilizar", color = Color(0xFFC3C8BF), style = MaterialTheme.typography.bodySmall)
            Text("Dois dedos para scroll", color = Color(0xFFC3C8BF), style = MaterialTheme.typography.labelSmall)
        }
    }
}
