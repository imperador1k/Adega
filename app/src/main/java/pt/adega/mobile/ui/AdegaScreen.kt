package pt.adega.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.delay
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject
import pt.adega.mobile.domain.LiveKeyboardSync
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.domain.PilotConnection
import pt.adega.mobile.domain.entertainmentApps

private val Gold = Color(0xFFE5C498)
private val Ink = Color(0xFF111411)
private val Panel = Color(0xFF222822)
private val Soft = Color(0xFFC3C8BF)
private val Green = Color(0xFF95D5A5)

@Composable
fun AdegaTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = darkColorScheme(primary = Gold, onPrimary = Ink, background = Ink,
        onBackground = Color(0xFFF4F4EF), surface = Panel, onSurface = Color(0xFFF4F4EF),
        surfaceVariant = Color(0xFF303830), onSurfaceVariant = Soft, error = Color(0xFFFFB4AB)), content = content)
}

@Composable
fun AdegaScreen(model: AdegaViewModel) {
    val state = model.state
    Column(Modifier.fillMaxSize().safeDrawingPadding().padding(horizontal = 20.dp)) {
        Row(Modifier.fillMaxWidth().padding(vertical = 18.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("adega.", color = Gold, fontSize = 34.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.weight(1f))
            Text("ACER · PILOTO", color = Soft, fontSize = 10.sp)
        }
        if (state.identity == null || state.identity.role == "GUEST") LoginScreen(state, model)
        else Dashboard(state, model)
    }
}

@Composable
private fun LoginScreen(state: MobileState, model: AdegaViewModel) {
    var account by remember { mutableStateOf("owner") }
    var password by remember { mutableStateOf("") } // Não guardar a palavra-passe no estado persistente.
    var rememberDevice by remember { mutableStateOf(true) }
    val pending = state.pendingSwitch
    var guestOpen by remember { mutableStateOf(state.identity?.role == "GUEST") }
    if ((guestOpen || state.identity?.role == "GUEST") && !model.hasSavedSession && model.connection.secure) {
        GuestSocialScreen(model) { guestOpen = false }
        return
    }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text("Bem-vindo à ADEGA", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text("O teu espaço. O teu comando.", color = Soft)
        if (model.connection.secure) {
            OutlinedButton(onClick = { model.discoverServer() }, enabled = !state.busy && pending == null,
                modifier = Modifier.fillMaxWidth()) { Text("Procurar ADEGA automaticamente") }
            var address by remember(model.lanAddress) { mutableStateOf(model.lanAddress) }
            OutlinedTextField(address, { address = it.take(15) }, label = { Text("Endereço IP da ADEGA") }, singleLine = true,
                modifier = Modifier.fillMaxWidth(), enabled = !state.busy && pending == null)
            TextButton(onClick = { model.updateLanAddress(address) }, enabled = !state.busy && pending == null && address.trim() != model.lanAddress) { Text("Guardar endereço") }
        }
        if (model.hasSavedSession) {
            Text("Dispositivo registado", color = Gold)
            Message(state)
            if (state.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
            else {
                Button(onClick = model::restoreSaved, modifier = Modifier.fillMaxWidth()) { Text("Voltar a ligar") }
                OutlinedButton(onClick = model::forgetSaved, modifier = Modifier.fillMaxWidth()) { Text("Esquecer dispositivo") }
            }
            Text("Liga-te à rede privada da ADEGA. Esquecer elimina apenas as credenciais locais.", color = Soft)
            return@Column
        }
        Text(if (model.connection.secure) "Piloto real · Ligação segura" else "Piloto real · Túnel SSH", color = Gold, style = MaterialTheme.typography.labelMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PilotConnection.values().forEach { mode ->
                FilterChip(selected = model.connection == mode, onClick = { password = ""; model.selectConnection(mode) }, label = { Text(mode.label) }, enabled = !state.busy && pending == null)
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = account == "owner", onClick = { account = "owner"; password = "" }, label = { Text("Owner") }, enabled = !state.busy && pending == null)
            FilterChip(selected = account == "admin", onClick = { account = "admin"; password = "" }, label = { Text("Administrador") }, enabled = !state.busy && pending == null)
        }
        if (pending != null) {
            Card(colors = CardDefaults.cardColors(containerColor = Panel), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Recuperar a sessão", color = Gold, fontWeight = FontWeight.Bold)
                    Text("A sessão anterior da conta ${if (pending.account == "owner") "Owner" else "Administrator"} será terminada, incluindo o seu direito de controlo. As contas e os dados permanecem intactos.", color = Soft)
                    Text("Introduz novamente a palavra-passe para confirmar.", color = Soft)
                }
            }
        }
        OutlinedTextField(value = password, onValueChange = { password = it.take(128) }, label = { Text("Palavra-passe de teste") }, singleLine = true,
            enabled = !state.busy, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth())
        if (model.connection.secure) Row(verticalAlignment = Alignment.CenterVertically) {
            androidx.compose.material3.Checkbox(checked = rememberDevice, onCheckedChange = { rememberDevice = it }, enabled = !state.busy)
            Text("Lembrar este dispositivo", color = Soft)
        }
        Message(state)
        if (pending != null) {
            Button(onClick = { val entered = password; password = ""; model.login(pending.account, entered, true, rememberDevice) }, enabled = !state.busy && password.isNotEmpty(), modifier = Modifier.fillMaxWidth().heightIn(min = 54.dp)) { Text("Substituir sessão anterior") }
            OutlinedButton(onClick = { password = ""; model.cancelSwitch() }, enabled = !state.busy, modifier = Modifier.fillMaxWidth()) { Text("Cancelar") }
        } else {
            Button(onClick = { val entered = password; password = ""; model.login(account, entered, false, rememberDevice) }, enabled = !state.busy && password.isNotEmpty(), modifier = Modifier.fillMaxWidth().heightIn(min = 54.dp)) { Text("Iniciar sessão") }
        }
        if (model.connection.secure && pending == null) OutlinedButton(onClick = { password = ""; guestOpen = true }, enabled = !state.busy, modifier = Modifier.fillMaxWidth()) { Text("Entrar como convidado") }
        if (state.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        Text(if (model.connection.secure) "Liga-te à rede privada da ADEGA. A descoberta verifica o certificado; o endereço manual continua disponível." else "Túnel SSH necessário: ${model.connection.host}:8766. No modo USB configura adb reverse.", color = Soft, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun Message(state: MobileState) {
    if (state.message.isNotBlank()) Text(state.message, color = if (state.error) MaterialTheme.colorScheme.error else Green, style = MaterialTheme.typography.bodyMedium)
}

@Composable
private fun Dashboard(state: MobileState, model: AdegaViewModel) {
    var tab by remember { mutableStateOf(0) }
    val identity = state.identity ?: return
    val control = state.control
    Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth()) {
            Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(when { control == null -> "Estado por confirmar"; control.inControl -> "Tens o comando"; control.controller == null -> "Comando disponível"; else -> "Em controlo: ${control.controller.role}" }, color = if (control?.inControl == true) Green else Soft, modifier = Modifier.weight(1f), fontSize = 13.sp)
                when {
                    control?.inControl == true -> TextButton(onClick = model::release, enabled = state.canSend) { Text("Libertar") }
                    control == null -> TextButton(onClick = { model.refresh() }, enabled = !state.busy) { Text("Atualizar") }
                    else -> TextButton(onClick = model::acquire, enabled = state.canAcquire) { Text("Assumir") }
                }
            }
        }
        if (state.error || tab != 1) Message(state)
        Column(Modifier.weight(1f).fillMaxWidth().then(if (tab == 1) Modifier else Modifier.verticalScroll(rememberScrollState())), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            when (tab) {
                0 -> HomeScreen(state, model)
                1 -> RemoteScreen(state, model)
                2 -> HostSocialScreen(model)
                3 -> {
                    Text("Definições", style = MaterialTheme.typography.headlineSmall)
                    Text("${identity.displayName} · ${identity.role}", color = Gold)
                    Text(if (model.hasSavedSession) "Dispositivo lembrado · credenciais protegidas" else "Sessão em memória", color = Soft)
                    Text("Pedidos de input aceites: ${state.pointerAccepted}", color = Soft)
                    state.pointerLatencyMs?.let { Text("Resposta input: ~${it} ms", color = Soft) }
                    Button(onClick = model::logout, enabled = !state.busy, modifier = Modifier.fillMaxWidth()) { Text("Terminar sessão") }
                    Text("Sem controlo de energia nesta versão.", color = Soft)
                }
            }
        }
        NavigationBar(containerColor = Panel) {
            listOf("Início", "Comando", "Social", "Definições").forEachIndexed { index, label ->
                NavigationBarItem(selected = tab == index, onClick = { tab = index }, icon = { Text(listOf("⌂", "↔", "◎", "⚙")[index], fontSize = 23.sp) }, label = { Text(label, fontSize = 10.sp) })
            }
        }
    }
}

@Composable
private fun HomeScreen(state: MobileState, model: AdegaViewModel) {
    Text("O que vamos fazer?", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
    Text("Escolhe uma aplicação. Os pedidos atuam no Acer.", color = Soft)
    entertainmentApps.chunked(2).forEach { pair ->
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            pair.forEach { item ->
                Card(onClick = { model.action("app.launch", JSONObject().put("id", item.id)) }, enabled = state.canSend,
                    colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(18.dp), modifier = Modifier.weight(1f).heightIn(min = 106.dp)) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(item.title, fontWeight = FontWeight.Bold, color = Gold, fontSize = 18.sp)
                        Text(item.subtitle, color = Soft, fontSize = 12.sp)
                    }
                }
            }
        }
    }
}

@Composable
internal fun RemoteScreen(state: MobileState, model: AdegaViewModel) {
    var sensitivity by remember { mutableStateOf(1.75f) }
    var keyboardOpen by remember { mutableStateOf(false) }
    var controlsOpen by remember { mutableStateOf(false) }
    val generation = state.control?.controller?.generation
    LaunchedEffect(generation, state.canTrackPointer) {
        if (!state.canTrackPointer) keyboardOpen = false
    }
    Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text("Comando", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
            TextButton(onClick = { controlsOpen = true }) { Text("Opções") }
        }
        PrecisionTouchpad(state, model, Modifier.weight(1f).fillMaxWidth(), sensitivity)
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { keyboardOpen = true }, enabled = state.canTrackPointer, modifier = Modifier.weight(1f).heightIn(min = 52.dp)) { Text("Teclado") }
            OutlinedButton(onClick = { model.action("app.home") }, enabled = state.canSend, modifier = Modifier.heightIn(min = 52.dp)) { Text("ADEGA") }
        }
    }
    if (controlsOpen) AlertDialog(onDismissRequest = { controlsOpen = false }, title = { Text("Opções do comando") }, text = {
        Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Sensibilidade: ${(sensitivity * 100).toInt()}%")
            Slider(value = sensitivity, onValueChange = { sensitivity = it }, valueRange = 0.5f..4f, steps = 13)
            if (state.identity?.role != "GUEST") {
            Text("Áudio")
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf("−" to -5, "+" to 5).forEach { (label, delta) ->
                OutlinedButton(onClick = { model.action("audio.volume", JSONObject().put("delta", delta)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Vol $label") }
            }
            OutlinedButton(onClick = { model.action("audio.mute") }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Mute") }
        }
            Text("Reprodução")
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                listOf("Anterior" to "previous", "Play" to "play_pause", "Seguinte" to "next").forEach { (label, operation) ->
                    OutlinedButton(onClick = { model.action("media.transport", JSONObject().put("operation", operation)) }, enabled = state.canSend, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 2.dp)) { Text(label, fontSize = 11.sp) }
                }
            }
            }
            Text("Navegação")
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                listOf("←" to "Left", "↑" to "Up", "↓" to "Down", "→" to "Right").forEach { (label, key) ->
                    OutlinedButton(onClick = { model.liveKey(key) }, enabled = state.canTrackPointer, modifier = Modifier.weight(1f), contentPadding = PaddingValues(0.dp)) { Text(label) }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                listOf("OK" to "Return", "Voltar" to "Escape", "Tab" to "Tab").forEach { (label, key) ->
                    OutlinedButton(onClick = { model.liveKey(key) }, enabled = state.canTrackPointer, modifier = Modifier.weight(1f), contentPadding = PaddingValues(0.dp)) { Text(label) }
                }
            }
            Text("Pedidos aceites: ${state.pointerAccepted}", color = Soft)
            state.pointerLatencyMs?.let { Text("Resposta input: ~${it} ms", color = Soft) }
        }
    }, confirmButton = { TextButton(onClick = { controlsOpen = false }) { Text("Fechar") } })
    if (keyboardOpen && state.canTrackPointer) key(generation) {
        LiveKeyboard(state, model, onClose = { keyboardOpen = false })
    }
}

@OptIn(androidx.compose.ui.ExperimentalComposeUiApi::class)
@Composable
private fun LiveKeyboard(state: MobileState, model: AdegaViewModel, onClose: () -> Unit) {
    var field by remember { mutableStateOf(TextFieldValue("")) }
    val sync = remember { LiveKeyboardSync() }
    var problem by remember { mutableStateOf("") }
    var editorEpoch by remember { mutableStateOf(0) }
    val activeEpoch = editorEpoch
    val focus = remember(activeEpoch) { FocusRequester() }
    fun restoreField() {
        field = TextFieldValue(sync.text, TextRange(sync.text.length))
    }
    fun update(next: TextFieldValue) {
        if (activeEpoch != editorEpoch) return
        // Enviar também texto em composição. Manter a seleção e composição do IME
        // evita reiniciar a ligação do teclado a cada carácter.
        if (sync.replace(next.text, model::liveInput)) {
            field = next
            problem = ""
        } else {
            restoreField()
            problem = "Texto não aceite ou fila cheia. Tenta novamente."
        }
    }
    fun enter() {
        if (activeEpoch != editorEpoch) return
        if (sync.enter(field.text, model::liveInput)) {
            field = TextFieldValue("")
            problem = ""
            // Reiniciar o editor após Enter para que uma composição antiga não
            // volte a inserir a palavra anterior. Ignorar callbacks do editor antigo.
            editorEpoch++
        } else problem = "Enter não aceite. Aguarda e tenta novamente."
    }
    fun backspace() {
        if (activeEpoch != editorEpoch) return
        if (sync.backspace(model::liveInput)) {
            restoreField()
            problem = ""
        } else problem = "Não foi possível apagar. Tenta novamente."
    }
    Dialog(onDismissRequest = onClose) {
        val keyboard = LocalSoftwareKeyboardController.current
        Surface(shape = RoundedCornerShape(20.dp), color = Panel) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Teclado remoto", style = MaterialTheme.typography.headlineSmall, color = Gold)
                Text("Escreve aqui. O texto é enviado à medida que escreves.", color = Soft, style = MaterialTheme.typography.bodySmall)
                key(activeEpoch) {
                    OutlinedTextField(value = field, onValueChange = { update(it) }, label = { Text("Escrever") }, singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text, autoCorrect = false, imeAction = ImeAction.Done),
                        keyboardActions = KeyboardActions(onDone = { enter() }), modifier = Modifier.fillMaxWidth().focusRequester(focus))
                }
                if (problem.isNotEmpty()) Text(problem, color = MaterialTheme.colorScheme.error)
                if (state.error) Message(state)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(onClick = { backspace() }, modifier = Modifier.weight(1f)) { Text("Apagar") }
                    Button(onClick = { enter() }, modifier = Modifier.weight(1f), enabled = state.canTrackPointer) { Text("Enter") }
                }
                Text("Não introduzas palavras-passe. O campo não reflete o texto já existente no Acer.", color = Soft, style = MaterialTheme.typography.labelSmall)
                TextButton(onClick = { keyboard?.hide(); onClose() }, modifier = Modifier.align(Alignment.End)) { Text("Fechar") }
            }
        }
        LaunchedEffect(activeEpoch) { focus.requestFocus(); delay(150); keyboard?.show() }
    }
}
