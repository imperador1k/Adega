package pt.adega.mobile.ui

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import org.json.JSONObject
import pt.adega.mobile.R
import pt.adega.mobile.domain.*
import pt.adega.mobile.ui.theme.*

private fun glyph(id: String) =
    when (id) {
        "spotify" -> R.drawable.ic_audiolines
        "youtube" -> R.drawable.ic_play
        "rtp" -> R.drawable.ic_tv
        "kodi" -> R.drawable.ic_clapperboard
        "radio" -> R.drawable.ic_radio
        "steam" -> R.drawable.ic_gamepad2
        "lutris" -> R.drawable.ic_disc3
        else -> R.drawable.ic_gamepad2
    }

@Composable
internal fun HomeScreen(state: MobileState, model: AdegaViewModel, remote: () -> Unit) {
    Feature("Olá, ${state.identity?.displayName}", "Abrir comando  →", onClick = remote)
    Heading("Entretenimento")
    Notice(
        if (state.canTrackPointer) "Escolhe o que queres abrir na televisão."
        else "Assume o comando para abrir aplicações."
    )
    BoxWithConstraints {
        val scale = androidx.compose.ui.platform.LocalDensity.current.fontScale.coerceAtLeast(1f)
        val columns =
            when {
                maxWidth >= 640.dp * scale -> 4
                maxWidth >= 270.dp * scale -> 2
                else -> 1
            }
        Column(verticalArrangement = Arrangement.spacedBy(Design.gap)) {
            entertainmentApps.chunked(columns).forEach { group ->
                Row(horizontalArrangement = Arrangement.spacedBy(Design.gap)) {
                    group.forEach { app ->
                        Surface(
                            onClick = {
                                model.action("app.launch", JSONObject().put("id", app.id))
                            },
                            modifier = Modifier.weight(1f),
                            enabled = state.canSend,
                            shape = Design.radius,
                            color = if (state.canTrackPointer) Panel else Espresso,
                        ) {
                            Column(
                                Modifier.padding(16.dp),
                                verticalArrangement = Arrangement.spacedBy(4.dp),
                            ) {
                                Mark(
                                    glyph(app.id),
                                    color = if (state.canTrackPointer) Gold else Soft,
                                )
                                Text(app.title, style = AdegaType.titleMedium)
                                Text(app.subtitle, style = AdegaType.bodySmall, color = Soft)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
internal fun Sensitivity(model: AdegaViewModel) {
    Text("Sensibilidade · ${(model.sensitivity * 100).toInt()}%", style = AdegaType.titleMedium)
    Slider(
        model.sensitivity,
        model::adjustSensitivity,
        valueRange = .5f..4f,
        steps = 13,
        onValueChangeFinished = model::saveSensitivity,
    )
}

@Composable
internal fun Preferences(model: AdegaViewModel) {
    val state = model.state
    val user = state.identity ?: return
    var confirm by remember { mutableStateOf(false) }
    var diagnostics by remember { mutableStateOf(false) }
    val context = LocalContext.current
    val version = remember {
        context.packageManager.getPackageInfo(context.packageName, 0).versionName
    }
    Heading(user.displayName)
    Kicker(if (user.role == "OWNER") "Proprietário" else "Administrador")
    Notice(
        if (model.hasSavedSession) "Dispositivo de confiança · sessão protegida"
        else "Sessão apenas em memória"
    )
    HorizontalDivider()
    Sensitivity(model)
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Resposta tátil", Modifier.weight(1f))
        Switch(model.haptics, model::changeHaptics)
    }
    HorizontalDivider()
    Kicker("Ligação · ${model.connection.label}")
    Notice(
        if (state.control != null) "Estado recebido do servidor."
        else "Sem confirmação do servidor."
    )
    OutlinedButton(onClick = { model.refresh() }, enabled = !state.busy) {
        Text("Verificar ligação")
    }
    if(model.lastOk>0L) Notice("Última ligação · "+android.text.format.DateFormat.format("HH:mm:ss",model.lastOk))
    Notice("Acer · ${model.lanAddress}  ·  ${model.reconnects} reconexões")
    if(user.role=="OWNER") TextButton(onClick = { diagnostics = !diagnostics }) { Text("Diagnóstico do comando") }
    if (diagnostics && user.role=="OWNER") {
        var onlyErrors by remember { mutableStateOf(false) }
        TextButton({onlyErrors=!onlyErrors}){Text(if(onlyErrors)"Todos os eventos" else "Filtrar erros")}
        val lines=model.events.filter{!onlyErrors || "ERRO" in it}
        if(lines.isEmpty()) Notice("Sem ocorrências neste filtro.")
        lines.take(8).forEach { Notice(it) }
        OutlinedButton({
            val clipboard=context.getSystemService(android.content.ClipboardManager::class.java)
            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("ADEGA",lines.joinToString("\n")))
        },enabled=lines.isNotEmpty()){Text("Copiar diagnóstico sem dados pessoais")}
        Notice("Pedidos aceites · ${model.stats.accepted}")
        model.stats.latencyMs?.let { Notice("Tempo de resposta · ≈ $it ms") }
        Notice("Para configurar a rede, termina sessão e abre as opções avançadas.")
    }
    Notice("ADEGA Remote · $version")
    UpdatePreference(user.role=="OWNER")
    if(user.role=="OWNER") model.partyOwner()?.let{ AcerUpdates(model.lanAddress,it,model.foreground) }
    OutlinedButton(
        onClick = { confirm = true },
        enabled = !state.busy,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Text("Terminar sessão", color = Danger)
    }
    if (confirm)
        Confirm(
            "Terminar sessão?",
            "A sessão guardada neste dispositivo será removida.",
            "Terminar",
            state.busy,
            { confirm = false },
            model::logout,
        )
}
