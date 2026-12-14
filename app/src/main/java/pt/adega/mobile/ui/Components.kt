package pt.adega.mobile.ui

import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.graphics.*
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.*
import androidx.compose.ui.unit.*
import pt.adega.mobile.R
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.ui.theme.*

@Composable
internal fun Mark(
    id: Int,
    description: String? = null,
    color: Color = LocalContentColor.current,
    size: Dp = 22.dp,
) {
    Icon(painterResource(id), description, Modifier.size(size), tint = color)
}

@Composable
internal fun Brand() {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Mark(R.drawable.arch, color = Gold, size = 32.dp)
        Text("ADEGA", fontFamily = Editorial, fontSize = 23.sp, letterSpacing = 3.sp, color = Ivory)
    }
}

@Composable
internal fun Heading(title: String) {
    Text(title, Modifier.semantics { heading() }, style = AdegaType.headlineMedium)
}

@Composable
internal fun Kicker(text: String) {
    Text(text.uppercase(), style = AdegaType.labelSmall, letterSpacing = 1.6.sp, color = Gold)
}

@Composable
internal fun Feature(
    title: String,
    subtitle: String,
    branded: Boolean = false,
    onClick: (() -> Unit)? = null,
) {
    Surface(shape = Design.feature, modifier = Modifier.fillMaxWidth()) {
        Box(
            Modifier.then(
                if (onClick == null) Modifier
                else Modifier.clickable(role = Role.Button, onClick = onClick)
            )
        ) {
            Image(
                painterResource(R.drawable.lounge),
                null,
                Modifier.matchParentSize(),
                contentScale = ContentScale.Crop,
                alignment = Alignment.CenterEnd,
            )
            Column(
                Modifier.fillMaxWidth()
                    .background(
                        Brush.horizontalGradient(listOf(Deep, Deep.copy(.8f), Deep.copy(.22f)))
                    )
                    .background(Brush.verticalGradient(listOf(Color.Transparent, Deep.copy(.52f))))
                    .padding(Design.gutter),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (branded) Brand() else Mark(R.drawable.ic_touchpad, color = Gold, size = 32.dp)
                Spacer(Modifier.height(if (branded) 48.dp else 12.dp))
                Text(title, style = AdegaType.headlineMedium, color = Ivory)
                Text(subtitle, style = AdegaType.bodyMedium, color = Ivory)
            }
        }
    }
}

@Composable
internal fun Primary(label: String, enabled: Boolean, action: () -> Unit) {
    Button(
        action,
        Modifier.fillMaxWidth().heightIn(min = 54.dp),
        enabled = enabled,
        shape = Design.radius,
    ) {
        Text(label)
    }
}

@Composable
internal fun Notice(text: String, error: Boolean = false) {
    if (text.isNotBlank())
        Text(
            text,
            Modifier.semantics { liveRegion = LiveRegionMode.Polite },
            color = if (error) Danger else Soft,
            style = AdegaType.bodyMedium,
        )
}

@Composable internal fun Message(state: MobileState) = Notice(state.message, state.error)

@Composable
internal fun Confirm(
    title: String,
    detail: String,
    label: String,
    busy: Boolean,
    close: () -> Unit,
    confirm: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = close,
        title = { Text(title) },
        text = { Text(detail) },
        confirmButton = {
            TextButton(
                enabled = !busy,
                onClick = {
                    close()
                    confirm()
                },
            ) {
                Text(label, color = Danger)
            }
        },
        dismissButton = { TextButton(close) { Text("Cancelar") } },
    )
}

// Only animate the incoming destination. Leaving the remote must immediately dispose its input.
@Composable
internal fun Entrance(content: @Composable () -> Unit) {
    val progress = remember { Animatable(0f) }
    LaunchedEffect(Unit) { progress.animateTo(1f, tween(Design.motion, easing = Design.easing)) }
    Box(
        Modifier.graphicsLayer {
            alpha = .5f + .5f * progress.value
            translationY = 8.dp.toPx() * (1f - progress.value)
        }
    ) {
        content()
    }
}
