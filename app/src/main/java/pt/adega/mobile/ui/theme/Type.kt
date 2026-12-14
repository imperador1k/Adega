package pt.adega.mobile.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.*
import androidx.compose.ui.unit.sp
import pt.adega.mobile.R

val Editorial = FontFamily(Font(R.font.cormorant))
private val Sans = FontFamily(Font(R.font.manrope), Font(R.font.manrope_bold, FontWeight.Bold))

private fun type(size: Int, line: Int, bold: Boolean = false, family: FontFamily = Sans) =
    TextStyle(
        fontFamily = family,
        fontSize = size.sp,
        lineHeight = line.sp,
        fontWeight = if (bold) FontWeight.Bold else FontWeight.Normal,
    )

val AdegaType =
    Typography(
        displaySmall = type(40, 44, family = Editorial),
        headlineLarge = type(36, 40, family = Editorial),
        headlineMedium = type(32, 36, family = Editorial),
        headlineSmall = type(28, 32, family = Editorial),
        titleLarge = type(21, 27, true),
        titleMedium = type(17, 24, true),
        titleSmall = type(15, 21, true),
        bodyLarge = type(16, 24),
        bodyMedium = type(14, 21),
        bodySmall = type(13, 19),
        labelLarge = type(15, 20, true),
        labelMedium = type(13, 18, true),
        labelSmall = type(11, 16, true),
    )
