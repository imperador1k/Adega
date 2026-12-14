package pt.adega.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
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
import pt.adega.mobile.domain.MobileState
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
            Text("DEV / SIMULAÇÃO", color = Soft, fontSize = 10.sp)
        }
        if (state.identity == null) LoginScreen(state, model)
        else Dashboard(state, model)
    }
}

@Composable
private fun LoginScreen(state: MobileState, model: AdegaViewModel) {
    var account by remember { mutableStateOf("owner") }
    var password by remember { mutableStateOf("") } // Não guardar a palavra-passe no estado persistente.
    val pending = state.pendingSwitch
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text("Bem-vindo à ADEGA", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text("O teu espaço. O teu comando.", color = Soft)
        Text("Ambiente de desenvolvimento · Emulador Android", color = Gold, style = MaterialTheme.typography.labelMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = account == "owner", onClick = { account = "owner"; password = "" }, label = { Text("Owner") }, enabled = !state.busy && pending == null)
            FilterChip(selected = account == "admin", onClick = { account = "admin"; password = "" }, label = { Text("Administrador") }, enabled = !state.busy && pending == null)
        }
        OutlinedTextField(value = password, onValueChange = { password = it.take(128) }, label = { Text("Palavra-passe de teste") }, singleLine = true,
            enabled = !state.busy, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth())
        Message(state)
        if (pending != null) {
            Button(onClick = { val entered = password; password = ""; model.login(pending.account, entered, true) }, enabled = !state.busy && password.isNotEmpty(), modifier = Modifier.fillMaxWidth().heightIn(min = 54.dp)) { Text("Confirmar troca de dispositivo") }
            OutlinedButton(onClick = { password = ""; model.cancelSwitch() }, enabled = !state.busy, modifier = Modifier.fillMaxWidth()) { Text("Cancelar") }
        } else {
            Button(onClick = { val entered = password; password = ""; model.login(account, entered, false) }, enabled = !state.busy && password.isNotEmpty(), modifier = Modifier.fillMaxWidth().heightIn(min = 54.dp)) { Text("Iniciar sessão") }
        }
        if (state.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        Text("Servidor de desenvolvimento: 10.0.2.2:8766. Não utilizar credenciais definitivas.", color = Soft, style = MaterialTheme.typography.bodySmall)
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
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("${identity.displayName} · ${identity.role}", color = Gold, fontWeight = FontWeight.SemiBold)
                Text(when { control == null -> "Estado por confirmar"; control.inControl -> "Tens o comando"; control.controller == null -> "Comando disponível"; else -> "Em controlo: ${control.controller.role}" }, color = if (control?.inControl == true) Green else Soft)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (control?.inControl == true) OutlinedButton(onClick = model::release, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Libertar") }
                    else Button(onClick = model::acquire, enabled = state.canAcquire, modifier = Modifier.weight(1f)) { Text("Assumir comando") }
                    OutlinedButton(onClick = { model.refresh() }, enabled = !state.busy) { Text("Atualizar") }
                }
            }
        }
        Message(state)
        Box(Modifier.fillMaxWidth().height(4.dp)) {
            if (state.busy && !state.pointerSending) LinearProgressIndicator(Modifier.fillMaxWidth())
        }
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            when (tab) {
                0 -> HomeScreen(state, model)
                1 -> RemoteScreen(state, model)
                2 -> { Text("Social", style = MaterialTheme.typography.headlineSmall); Text("Convidados e Party Mode serão integrados numa versão posterior.", color = Soft) }
                3 -> {
                    Text("Definições", style = MaterialTheme.typography.headlineSmall)
                    Text("Sessão em memória · sem emparelhamento persistente nesta versão.", color = Soft)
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
    Text("Escolhe uma aplicação. Os pedidos são simulados.", color = Soft)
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
private fun RemoteScreen(state: MobileState, model: AdegaViewModel) {
    var text by remember { mutableStateOf("") }
    Text("Comando universal", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
    Text("Desliza para mover. Toca para clicar. Modo de simulação.", color = Soft)
    PrecisionTouchpad(state, model)
    @Composable fun key(label: String, value: String, modifier: Modifier = Modifier) {
        OutlinedButton(onClick = { model.action("keyboard.key", JSONObject().put("key", value)) }, enabled = state.canSend, modifier = modifier.heightIn(min = 48.dp)) { Text(label) }
    }
    @Composable fun move(label: String, dx: Int, dy: Int, modifier: Modifier = Modifier) {
        OutlinedButton(onClick = { model.action("pointer.move", JSONObject().put("dx", dx).put("dy", dy)) }, enabled = state.canSend, modifier = modifier.heightIn(min = 48.dp)) { Text(label) }
    }
    Text("Rato", color = Gold, fontWeight = FontWeight.Bold)
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        move("←", -30, 0, Modifier.weight(1f)); move("↑", 0, -30, Modifier.weight(1f)); move("↓", 0, 30, Modifier.weight(1f)); move("→", 30, 0, Modifier.weight(1f))
    }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        OutlinedButton(onClick = { model.action("pointer.click", JSONObject().put("button", "left").put("count", 1)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Clique esq.") }
        OutlinedButton(onClick = { model.action("pointer.click", JSONObject().put("button", "right").put("count", 1)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Clique dir.") }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        OutlinedButton(onClick = { model.action("pointer.scroll", JSONObject().put("steps", 2)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Scroll ↑") }
        OutlinedButton(onClick = { model.action("pointer.scroll", JSONObject().put("steps", -2)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Scroll ↓") }
    }
    OutlinedButton(onClick = { model.action("pointer.click", JSONObject().put("button", "left").put("count", 2)) }, enabled = state.canSend, modifier = Modifier.fillMaxWidth()) { Text("Duplo clique") }
    Text("Navegação", color = Gold, fontWeight = FontWeight.Bold)
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { key("←", "Left", Modifier.weight(1f)); key("↑", "Up", Modifier.weight(1f)); key("↓", "Down", Modifier.weight(1f)); key("→", "Right", Modifier.weight(1f)) }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { key("OK", "Return", Modifier.weight(1f)); key("Voltar", "Escape", Modifier.weight(1f)); OutlinedButton(onClick = { model.action("app.home") }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("ADEGA") } }
    OutlinedTextField(value = text, onValueChange = { text = it.take(256) }, label = { Text("Texto de teste") }, singleLine = true, enabled = state.canSend, modifier = Modifier.fillMaxWidth())
    Button(onClick = { val entered = text; text = ""; model.action("keyboard.text", JSONObject().put("text", entered)) }, enabled = state.canSend && text.isNotEmpty(), modifier = Modifier.fillMaxWidth()) { Text("Enviar texto") }
    Text("Áudio", color = Gold, fontWeight = FontWeight.Bold)
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        OutlinedButton(onClick = { model.action("audio.volume", JSONObject().put("delta", -5)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Vol −") }
        OutlinedButton(onClick = { model.action("audio.mute") }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Mute") }
        OutlinedButton(onClick = { model.action("audio.volume", JSONObject().put("delta", 5)) }, enabled = state.canSend, modifier = Modifier.weight(1f)) { Text("Vol +") }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        listOf("Anterior" to "previous", "Play/Pause" to "play_pause", "Seguinte" to "next").forEach { (label, operation) ->
            OutlinedButton(onClick = { model.action("media.transport", JSONObject().put("operation", operation)) }, enabled = state.canSend, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 4.dp)) { Text(label, fontSize = 12.sp) }
        }
    }
    Spacer(Modifier.height(8.dp))
}
