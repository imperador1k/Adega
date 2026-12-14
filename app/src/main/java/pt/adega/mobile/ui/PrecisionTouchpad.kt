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
import kotlin.math.roundToInt

@Composable
fun PrecisionTouchpad(state: MobileState, model: AdegaViewModel) {
    var sensitivity by remember { mutableStateOf(1.0f) }
    val currentSensitivity by rememberUpdatedState(sensitivity)
    val generation = state.control?.controller?.generation
    val enabled = state.canTrackPointer
    val shape = RoundedCornerShape(20.dp)
    // Pending motion must not cross a tab change or lease generation.
    DisposableEffect(model, generation, enabled) {
        onDispose { model.cancelPointer() }
    }
    Box(
        Modifier.fillMaxWidth().height(220.dp).clip(shape)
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
                    var cancelled = false
                    do {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id }
                        if (event.changes.any { it.id != down.id && it.pressed } || change == null || change.isConsumed) cancelled = true
                        if (change != null && !cancelled) {
                            val displacement = change.position - origin
                            if (!moving && displacement.getDistance() >= viewConfiguration.touchSlop) {
                                moving = true
                                if (change.pressed) model.pointerMove((displacement.x / density * currentSensitivity).toDouble(), (displacement.y / density * currentSensitivity).toDouble())
                            } else if (moving && change.pressed) {
                                val delta = change.position - change.previousPosition
                                model.pointerMove((delta.x / density * currentSensitivity).toDouble(), (delta.y / density * currentSensitivity).toDouble())
                            }
                            if (!change.pressed && !moving && change.uptimeMillis - downTime <= 300L) model.pointerTap()
                        }
                        // Own the gesture rather than scrolling the surrounding column.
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
            Text(if (enabled) "Desliza · Toca para clicar" else "Assume o comando para utilizar", color = Color(0xFFC3C8BF), style = MaterialTheme.typography.bodySmall)
            Text("Pedidos aceites: ${state.pointerAccepted}", color = Color(0xFF95D5A5), style = MaterialTheme.typography.labelSmall)
        }
    }
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text("Sensibilidade", color = Color(0xFFC3C8BF), modifier = Modifier.weight(1f))
        Text("${(sensitivity * 100).roundToInt()}%", color = Color(0xFFE5C498))
    }
    Slider(value = sensitivity, onValueChange = { sensitivity = it }, valueRange = 0.5f..2f, steps = 5, enabled = enabled)
}
