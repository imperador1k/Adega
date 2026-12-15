package pt.adega.mobile.ui

import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.input.*
import androidx.compose.ui.unit.dp
import pt.adega.mobile.R
import pt.adega.mobile.domain.*
import pt.adega.mobile.ui.theme.*

@Composable
internal fun NetworkPermission(allow: () -> Unit) {
    val context = LocalContext.current
    Box(Modifier.fillMaxSize().safeDrawingPadding(), contentAlignment = Alignment.Center) {
        Column(
            Modifier.widthIn(max = 520.dp)
                .verticalScroll(rememberScrollState())
                .padding(Design.gutter),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Feature("Encontra a ADEGA", "Liga-te ao Wi-Fi do espaço para começar.", true)
            Text(
                "Autoriza o acesso à rede local para encontrar a televisão e enviar comandos.",
                color = Soft,
            )
            Primary("Permitir acesso à rede local", true, allow)
            TextButton(
                onClick = {
                    context.startActivity(
                        Intent(
                            Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.parse("package:" + context.packageName),
                        )
                    )
                }
            ) {
                Text("Abrir definições do Android")
            }
        }
    }
}

@Composable
internal fun Welcome(model: AdegaViewModel, games: (() -> Unit)? = null) {
    val state = model.state
    val pending = state.pendingSwitch
    val secure = model.connection.secure
    val idle = !state.busy
    val editable = idle && pending == null
    val visit = model.guestVisit
    var host by rememberSaveable { mutableStateOf(false) }
    var forget by remember { mutableStateOf(false) }
    var advanced by remember { mutableStateOf(false) }
    if (visit != null && !model.hasSavedSession && secure) {
        Box(Modifier.widthIn(max = 720.dp).fillMaxSize().padding(horizontal = Design.gutter)) {
            GuestSocialScreen(model, visit) { model.guestVisit = null }
        }
        return
    }
    BackHandler(advanced || pending != null || host) {
        if (idle)
            when {
                advanced -> advanced = false
                pending != null -> model.cancelSwitch()
                else -> host = false
            }
    }
    Column(
        Modifier.widthIn(max = 520.dp)
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(Design.gutter),
        verticalArrangement = Arrangement.spacedBy(Design.gap, Alignment.CenterVertically),
    ) {
        Feature("Bem-vindo à ADEGA", "Boa música. Boa companhia.", true)
        if (!secure)
            Notice(
                "Diagnóstico · ${model.connection.label} · Requer túnel SSH. Não uses credenciais reais.",
                true,
            )
        if (pending == null) Message(state)
        if (games != null && pending == null && !host) OutlinedButton(games, Modifier.fillMaxWidth()) { Text("After Hours · Jogos") }
        if (!idle) LinearProgressIndicator(Modifier.fillMaxWidth())
        when {
            model.hasSavedSession -> {
                Heading("Volta a entrar")
                Notice("Este dispositivo já está registado. Liga-te ao Wi-Fi da ADEGA.")
                Primary("Voltar a ligar", idle, model::restoreSaved)
                TextButton(onClick = { forget = true }, enabled = idle) {
                    Text("Esquecer dispositivo")
                }
                if (forget)
                    Confirm(
                        "Esquecer dispositivo?",
                        "As credenciais guardadas neste telemóvel serão apagadas. A sessão no servidor pode continuar ativa.",
                        "Esquecer",
                        !idle,
                        { forget = false },
                        model::forgetSaved,
                    )
            }
            pending != null || host || !secure -> HostLogin(model) { host = false }
            else -> {
                Notice("Junta-te ao convívio com o teu nome. O anfitrião confirma a tua entrada.")
                Primary("Entrar como convidado", idle) { model.guestVisit = GuestVisit() }
                OutlinedButton(
                    { host = true },
                    Modifier.fillMaxWidth().heightIn(min = 52.dp),
                    enabled = idle,
                    shape = Design.radius,
                ) {
                    Text("Acesso do anfitrião")
                }
            }
        }
        if (pending == null) {
            HorizontalDivider()
            if (secure)
                TextButton(
                    onClick = {
                        advanced = false
                        model.discoverServer()
                    },
                    enabled = editable,
                ) {
                    Mark(R.drawable.ic_refreshcw)
                    Spacer(Modifier.width(8.dp))
                    Text("Encontrar automaticamente")
                }
            if (secure) ScanButton(editable, model::scanCode)
            TextButton(onClick = { advanced = !advanced }, enabled = editable) {
                if (secure) { Mark(R.drawable.ic_keyboard); Spacer(Modifier.width(8.dp)) }
                Text(
                    if (advanced) "Ocultar opções de ligação" else if (secure) "Introduzir IP manualmente" else "Opções avançadas de ligação",
                    color = Soft,
                )
            }
            AnimatedVisibility(advanced) { Column { ConnectionOptions(model); UpdatePreference() } }
        }
    }
}

@Composable
private fun HostLogin(model: AdegaViewModel, back: () -> Unit) {
    val pending = model.state.pendingSwitch
    var account by rememberSaveable { mutableStateOf(pending?.account ?: "owner") }
    var password by remember(model.connection, pending) { mutableStateOf("") }
    var trusted by rememberSaveable { mutableStateOf(true) }
    val idle = !model.state.busy
    Heading(if (pending == null) "Acesso do anfitrião" else "Mudar de dispositivo?")
    if (pending == null) {
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val perRow =
                if (maxWidth < 310.dp * LocalDensity.current.fontScale.coerceAtLeast(1f)) 1 else 2
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                maxItemsInEachRow = perRow,
            ) {
                listOf("owner" to "Proprietário", "admin" to "Administrador").forEach { (id, label)
                    ->
                    FilterChip(
                        account == id,
                        {
                            account = id
                            password = ""
                        },
                        { Text(label) },
                        Modifier.weight(1f).heightIn(min = Design.touch),
                        enabled = idle,
                    )
                }
            }
        }
    } else
        Notice(
            "A outra sessão desta conta vai terminar e perder o comando. Volta a introduzir a palavra-passe para confirmar."
        )
    OutlinedTextField(
        password,
        { password = it.take(128) },
        Modifier.fillMaxWidth(),
        enabled = idle,
        singleLine = true,
        label = { Text("Palavra-passe") },
        visualTransformation = PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
    )
    if (model.connection.secure)
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(trusted, { trusted = it }, enabled = idle)
            Text("Lembrar este dispositivo", style = AdegaType.bodyMedium)
        }
    Primary(
        if (pending != null) "Substituir sessão anterior" else "Iniciar sessão",
        idle && password.isNotEmpty(),
    ) {
        val secret = password
        password = ""
        model.login(pending?.account ?: account, secret, pending != null, trusted)
    }
    if (pending != null || model.connection.secure)
        TextButton(
            onClick = {
                password = ""
                if (pending != null) model.cancelSwitch() else back()
            },
            enabled = idle,
        ) {
            Text(if (pending != null) "Cancelar" else "Voltar")
        }
}

@Composable
private fun ConnectionOptions(model: AdegaViewModel) {
    val idle = !model.state.busy
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Kicker("Ligação avançada")
        if (model.connection.secure) {
            var address by remember(model.lanAddress) { mutableStateOf(model.lanAddress) }
            OutlinedTextField(
                address,
                { address = it.take(15) },
                Modifier.fillMaxWidth(),
                enabled = idle,
                singleLine = true,
                label = { Text("Endereço IPv4 privado") },
            )
            TextButton(
                { model.updateLanAddress(address) },
                enabled = idle && address.isNotBlank(),
            ) {
                Text("Verificar e guardar")
            }
        }
        if (model.diagnosticsEnabled && !model.hasSavedSession) {
            Notice(
                "Desenvolvimento · USB e emulador requerem túnel SSH. Para USB configura também adb reverse."
            )
            PilotConnection.entries.forEach { mode ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(
                        mode == model.connection,
                        { model.selectConnection(mode) },
                        enabled = idle,
                    )
                    Text(mode.label)
                }
            }
        }
    }
}
