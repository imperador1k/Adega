package pt.adega.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import org.json.JSONObject
import pt.adega.mobile.R
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.ui.theme.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun RemoteScreen(state: MobileState, model: AdegaViewModel) {
    val generation = state.control?.controller?.generation
    var keyboard by remember(generation, state.canTrackPointer) { mutableStateOf(false) }
    var options by remember { mutableStateOf(false) }
    BoxWithConstraints(Modifier.fillMaxSize().padding(vertical = 8.dp)) {
        val compact = maxHeight < 320.dp && maxWidth >= 320.dp
        val showLabel = !compact && maxWidth > 320.dp
        @Composable
        fun keys() {
            FilledTonalIconButton(
                onClick = { model.action("app.home") },
                enabled = state.canSend,
                modifier = Modifier.size(Design.touch),
            ) {
                Mark(R.drawable.ic_house, "Voltar à ADEGA")
            }
            Button(
                onClick = { keyboard = true },
                enabled = state.canTrackPointer,
                shape = Design.radius,
                contentPadding = PaddingValues(12.dp),
                modifier = Modifier.heightIn(min = Design.touch),
            ) {
                Mark(R.drawable.ic_keyboard, "Teclado remoto")
                if (showLabel) {
                    Spacer(Modifier.width(8.dp))
                    Text("Teclado")
                }
            }
            FilledTonalIconButton(
                onClick = { options = true },
                modifier = Modifier.size(Design.touch),
            ) {
                Mark(R.drawable.ic_slidershorizontal, "Opções do comando")
            }
        }
        if (compact)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                PrecisionTouchpad(
                    state,
                    model,
                    Modifier.weight(1f).fillMaxHeight(),
                    model.sensitivity,
                )
                Column(
                    Modifier.verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    keys()
                }
            }
        else
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                PrecisionTouchpad(state, model, Modifier.weight(1f), model.sensitivity)
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    keys()
                }
            }
    }
    if (options)
        ModalBottomSheet(onDismissRequest = { options = false }, containerColor = Panel) {
            Column(
                Modifier.fillMaxWidth()
                    .verticalScroll(rememberScrollState())
                    .padding(Design.gutter),
                verticalArrangement = Arrangement.spacedBy(Design.gap),
            ) {
                Heading("Opções do comando")
                if (state.error) Message(state)
                if (state.identity?.role != "GUEST") {
                    AudioKeys(state.canSend, true, true) { name, args -> model.action(name, args) }
                }
                Kicker("Navegação")
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
                    listOf(
                            Triple(R.drawable.ic_arrowleft, "Esquerda", "Left"),
                            Triple(R.drawable.ic_arrowup, "Cima", "Up"),
                            Triple(R.drawable.ic_arrowdown, "Baixo", "Down"),
                            Triple(R.drawable.ic_arrowright, "Direita", "Right"),
                        )
                        .forEach { (icon, label, key) ->
                            FilledTonalIconButton(
                                { model.liveKey(key) },
                                enabled = state.canTrackPointer,
                                modifier = Modifier.size(Design.touch),
                            ) {
                                Mark(icon, label)
                            }
                        }
                }
                Row(Modifier.fillMaxWidth()) {
                    listOf("Voltar" to "Escape", "OK" to "Return", "Tab" to "Tab").forEach {
                        (label, key) ->
                        TextButton(
                            { model.liveKey(key) },
                            enabled = state.canTrackPointer,
                            modifier = Modifier.weight(1f),
                        ) {
                            Text(label)
                        }
                    }
                }
                Sensitivity(model)
                Notice(
                    "Um toque para clicar, dois para duplo clique. Mantém o dedo pousado para o clique direito. Desliza dois dedos para percorrer a página."
                )
                Primary("Fechar", true) { options = false }
            }
        }
    if (keyboard && state.canTrackPointer)
        key(generation) { LiveKeyboard(state, model) { keyboard = false } }
}

@Composable
internal fun AudioKeys(
    enabled: Boolean,
    volume: Boolean,
    playback: Boolean,
    send: (String, JSONObject) -> Unit,
) {
    @Composable
    fun key(icon: Int, label: String, action: () -> Unit) {
        FilledTonalIconButton(action, enabled = enabled, modifier = Modifier.size(52.dp)) {
            Mark(icon, label)
        }
    }
    if (volume) {
        Kicker("Volume")
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            key(R.drawable.ic_volume1, "Baixar volume") {
                send("audio.volume", JSONObject().put("delta", -5))
            }
            key(R.drawable.ic_volumex, "Silenciar ou repor") { send("audio.mute", JSONObject()) }
            key(R.drawable.ic_volume2, "Aumentar volume") {
                send("audio.volume", JSONObject().put("delta", 5))
            }
        }
    }
    if (playback) {
        Kicker("Reprodução")
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            key(R.drawable.ic_skipback, "Anterior") {
                send("media.transport", JSONObject().put("operation", "previous"))
            }
            key(R.drawable.ic_play, "Reproduzir ou pausar") {
                send("media.transport", JSONObject().put("operation", "play_pause"))
            }
            key(R.drawable.ic_skipforward, "Seguinte") {
                send("media.transport", JSONObject().put("operation", "next"))
            }
        }
    }
}
