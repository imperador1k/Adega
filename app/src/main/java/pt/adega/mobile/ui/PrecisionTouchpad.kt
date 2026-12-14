package pt.adega.mobile.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import pt.adega.mobile.ui.theme.*
import pt.adega.mobile.R
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.semantics.*
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.text.style.TextAlign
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
    val shape = Design.feature
    val contact = remember(generation, enabled) { mutableStateOf<Offset?>(null) }
    val feedback = LocalHapticFeedback.current
    fun click(right: Boolean) {
        model.pointerTap(right)
        if (model.haptics) feedback.performHapticFeedback(if (right) HapticFeedbackType.LongPress else HapticFeedbackType.TextHandleMove)
    }
    // Pending motion must not cross a tab change or lease generation.
    DisposableEffect(model, generation, enabled) {
        onDispose { model.cancelPointer() }
    }
    Box(
        modifier.fillMaxWidth().clip(shape)
            .background(Brush.verticalGradient(if (enabled) listOf(Raised, Panel, Espresso) else listOf(Espresso, Deep)))
            .border(1.dp, if (enabled) Brass else Line, shape)
            .semantics(mergeDescendants = true) {
                if (!enabled) disabled() else {
                    onClick("Clique esquerdo") { click(false); true }
                    onLongClick("Clique direito") { click(true); true }
                    customActions = listOf(CustomAccessibilityAction("Deslocar para cima") { model.pointerScroll(2); true },
                        CustomAccessibilityAction("Deslocar para baixo") { model.pointerScroll(-2); true })
                }
            }
            .pointerInput(enabled, generation, model) {
                if (!enabled) return@pointerInput
                awaitEachGesture {
                    val down = awaitFirstDown(requireUnconsumed = true)
                    down.consume()
                    contact.value = down.position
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
                                if (duration <= 300L) click(false)
                                else if (duration >= 500L) click(true)
                            }
                        }
                        // A cancelled gesture emits no additional input.
                        event.changes.forEach { it.consume() }
                    } while (event.changes.any { it.pressed })
                    contact.value = null
                }
            },
        contentAlignment = Alignment.Center
    ) {
        PadSurface(enabled, contact)
    }
}

@Composable
internal fun BoxScope.PadSurface(enabled: Boolean, contact: State<Offset?>) {
    Canvas(Modifier.matchParentSize()) {
        val step = 18.dp.toPx()
        var x = step / 2
        while (x < size.width) {
            var y = step / 2
            while (y < size.height) {
                drawCircle(Brass.copy(alpha = if (enabled) .20f else .09f), 1.dp.toPx(), Offset(x,y))
                y += step
            }
            x += step
        }
        contact.value?.let { drawCircle(Gold.copy(.12f), 40.dp.toPx(), it) }
        drawRoundRect(Brass.copy(.6f), Offset(size.width - 12.dp.toPx(),size.height * .36f),
            androidx.compose.ui.geometry.Size(2.dp.toPx(), size.height * .28f))
    }
    Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Mark(if (enabled) R.drawable.ic_mousepointer2 else R.drawable.ic_lockkeyhole,
            color = if (enabled) Gold else Soft, size = 28.dp)
        Text(if (enabled) "Desliza para mover" else "Comando inativo", style = AdegaType.titleMedium,
            textAlign = TextAlign.Center)
        Text(if (enabled) "Toca para clicar · Dois dedos para deslocar" else "Precisas de ter o comando para usar o touchpad.",
            color = Soft, style = AdegaType.bodySmall, textAlign = TextAlign.Center)
    }
}
