package pt.adega.mobile.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import pt.adega.mobile.ui.theme.*

@Preview(widthDp = 360, heightDp = 540)
@Preview(widthDp = 320, heightDp = 620, fontScale = 1.4f)
@Composable
private fun EntryPreview() {
    AdegaTheme {
        Surface(color = Deep) {
            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Feature("Bem-vindo à ADEGA", "Boa música. Boa companhia.", true)
                Notice("ADEGA encontrada. Identidade verificada.")
                Primary("Entrar como convidado", true) {}
            }
        }
    }
}

@Preview(widthDp = 360, heightDp = 460)
@Composable
private fun TouchPreview() {
    AdegaTheme {
        Surface(color = Panel) {
            Box(
                Modifier.fillMaxSize().background(Panel),
                contentAlignment = androidx.compose.ui.Alignment.Center,
            ) {
                PadSurface(true, remember { mutableStateOf(null) })
            }
        }
    }
}
