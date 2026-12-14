package pt.adega.mobile.ui.theme

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp

object Design {
    val gap = 12.dp
    val gutter = 20.dp
    val touch = 48.dp
    val radius = RoundedCornerShape(16.dp)
    val feature = RoundedCornerShape(24.dp)
    val elevation = 2.dp
    const val motion = 220
    val easing = FastOutSlowInEasing
}

private val palette =
    darkColorScheme(
        primary = Gold,
        onPrimary = Espresso,
        primaryContainer = Oak,
        onPrimaryContainer = Ivory,
        secondary = Brass,
        onSecondary = Deep,
        secondaryContainer = Raised,
        onSecondaryContainer = Gold,
        tertiary = Ready,
        onTertiary = Deep,
        background = Deep,
        onBackground = Ivory,
        surface = Espresso,
        onSurface = Ivory,
        surfaceVariant = Raised,
        onSurfaceVariant = Soft,
        surfaceContainerLowest = Deep,
        surfaceContainerLow = Espresso,
        surfaceContainer = Panel,
        surfaceContainerHigh = Panel,
        surfaceContainerHighest = Raised,
        outline = Brass,
        outlineVariant = Line,
        error = Danger,
        onError = Deep,
        surfaceTint = Brass,
    )

@Composable
fun AdegaTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = palette,
        typography = AdegaType,
        shapes =
            Shapes(
                RoundedCornerShape(8.dp),
                RoundedCornerShape(12.dp),
                Design.radius,
                RoundedCornerShape(20.dp),
                Design.feature,
            ),
        content = content,
    )
}
