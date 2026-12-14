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
import kotlinx.coroutines.delay

private fun JSONObject.rows(key: String): List<JSONObject> {
    val array = optJSONArray(key) ?: return emptyList()
    return (0 until array.length()).mapNotNull { array.optJSONObject(it) }
}
private fun JSONObject.permissions(): Set<String> {
    val array = optJSONArray("permissions") ?: return emptySet()
    return (0 until array.length()).map { array.optString(it) }.toSet()
}
private val delegatedPermissions = listOf(
    "VOLUME" to "Volume e silêncio", "PLAYBACK" to "Reprodução e faixas",
    "LAUNCH_SAFE_APP" to "Abrir Spotify, YouTube e Kodi",
    "SUGGEST_MUSIC" to "Sugerir músicas", "VOTE_MUSIC" to "Votar em músicas",
    "REMOTE_CONTROL" to "Touchpad e teclado (pessoa de confiança)"
)
private fun payload(vararg entries: Pair<String, Any>): JSONObject = JSONObject().apply {
    entries.forEach { (key, value) -> put(key, value) }
}

@Composable
fun HostSocialScreen(model: AdegaViewModel) {
    var snapshot by remember { mutableStateOf<JSONObject?>(null) }
    var message by remember { mutableStateOf("") }
    var title by remember { mutableStateOf("") }
    var endConfirm by remember { mutableStateOf(false) }
    var editingGuest by remember { mutableStateOf<String?>(null) }
    val busy = model.state.busy
    fun call(path: String, body: JSONObject? = null, after: () -> Unit = {}) {
        model.socialHost(path, body, { snapshot = it; message = ""; after() }, { message = it })
    }
    fun refresh() = call("")
    val g = snapshot?.optJSONObject("gathering")
    fun host(action: String, target: String? = null, enabled: Boolean? = null) {
        val gid = g?.optString("id") ?: return
        val body = payload("gathering_id" to gid, "action" to action)
        target?.let { body.put("target_id", it) }; enabled?.let { body.put("enabled", it) }
        call("/host", body)
    }
    // Poll only while this tab is visible; one request at a time through the existing worker.
    LaunchedEffect(Unit) {
        while (true) { if (!model.state.busy && model.connection.secure) refresh(); delay(5000) }
    }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Social", style = MaterialTheme.typography.headlineSmall, modifier = Modifier.weight(1f))
        TextButton(onClick = { refresh() }, enabled = !busy && model.connection.secure) { Text("Atualizar") }
    }
    if (!model.connection.secure) { Text("A área social requer a ligação Wi-Fi segura."); return }
    if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.error)
    if (snapshot == null) { Text("A consultar o convívio…"); return }
    if (g == null) {
        Text("Nenhum convívio ativo. Cria um para receber convidados.")
        OutlinedTextField(title, { title = it.take(80) }, label = { Text("Nome do convívio") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        Button(onClick = { call("/start", payload("title" to title)) { title = "" } }, enabled = !busy && title.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("Iniciar convívio") }
        return
    }
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(g.getString("title"), style = MaterialTheme.typography.titleLarge)
            Text("${snapshot?.rows("guests")?.size ?: 0} convidados · ${snapshot?.rows("requests")?.size ?: 0} pedidos")
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Party Mode", modifier = Modifier.weight(1f))
                Switch(checked = g.optBoolean("party_mode"), onCheckedChange = { host("party", enabled = it) }, enabled = !busy)
            }
            Text("Os convidados entram pela opção Convidado no ecrã inicial da ADEGA.", style = MaterialTheme.typography.bodySmall)
        }
    }
    Text("Pedidos de acesso", style = MaterialTheme.typography.titleMedium)
    val requests = snapshot?.rows("requests").orEmpty()
    if (requests.isEmpty()) Text("Sem pedidos.")
    requests.forEach { r ->
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp)) {
                Text(r.getString("display_name"))
                if (r.getString("state") == "PENDING") Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { host("approve",r.getString("id")) }, enabled = !busy) { Text("Aprovar") }
                    OutlinedButton(onClick = { host("reject",r.getString("id")) }, enabled = !busy) { Text("Rejeitar") }
                } else Text("Aprovado · aguarda entrada do convidado")
            }
        }
    }
    Text("Convidados", style = MaterialTheme.typography.titleMedium)
    val guests = snapshot?.rows("guests").orEmpty()
    if (guests.isEmpty()) Text("Nenhum convidado ligado.")
    guests.forEach { r ->
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(r.getString("display_name"), modifier = Modifier.weight(1f))
            TextButton(onClick = { editingGuest = r.getString("id") }, enabled = !busy) { Text("Permissões") }
            TextButton(onClick = { host("revoke",r.getString("id")) }, enabled = !busy) { Text("Revogar") }
        }
    }
    val selectedGuest = guests.firstOrNull { it.optString("id") == editingGuest }
    if (selectedGuest != null) AlertDialog(onDismissRequest = { editingGuest = null },
        title = { Text("Permissões: " + selectedGuest.optString("display_name")) },
        text = { Column(Modifier.verticalScroll(rememberScrollState())) {
            delegatedPermissions.filter { it.first != "REMOTE_CONTROL" || snapshot?.optBoolean("guest_remote_supported") == true }.forEach { (permission, label) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = permission in selectedGuest.permissions(), enabled = !busy,
                        onCheckedChange = { enabled -> call("/host", payload("gathering_id" to g.getString("id"),
                            "action" to "permission", "target_id" to selectedGuest.getString("id"), "permission" to permission, "enabled" to enabled)) })
                    Text(label)
                }
            }
            Text("O comando completo permite interagir com as aplicações e a sessão Linux restrita. Autoriza apenas pessoas de confiança.", style = MaterialTheme.typography.bodySmall)
            if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.error)
        } }, confirmButton = { TextButton(onClick = { editingGuest = null }) { Text("Fechar") } })
    MusicPanel(snapshot!!, busy, { body, after -> call("/music", body, after) },
        { body, success -> model.socialHost("/catalog/search", body, success, { message = it }) },
        { host("remove_music", it) })
    OutlinedButton(onClick = { endConfirm = true }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("Terminar convívio") }
    if (endConfirm) AlertDialog(onDismissRequest = { endConfirm = false }, title = { Text("Terminar convívio?") },
        text = { Text("Todos os acessos de convidados deste convívio serão revogados.") },
        confirmButton = { TextButton(onClick = { endConfirm = false; host("end") }, enabled = !busy) { Text("Terminar") } },
        dismissButton = { TextButton(onClick = { endConfirm = false }) { Text("Cancelar") } })
}

@Composable
private fun MusicPanel(snapshot: JSONObject, busy: Boolean, send: (JSONObject, () -> Unit) -> Unit, search: (JSONObject, (JSONObject) -> Unit) -> Unit, remove: ((String) -> Unit)? = null) {
    val g = snapshot.optJSONObject("gathering") ?: return
    val gid = g.getString("id")
    var title by remember(gid) { mutableStateOf("") }
    var artist by remember(gid) { mutableStateOf("") }
    var query by remember(gid) { mutableStateOf("") }
    var results by remember(gid) { mutableStateOf<List<JSONObject>>(emptyList()) }
    var searched by remember(gid) { mutableStateOf(false) }
    val active = g.optBoolean("party_mode")
    Text("Sugestões musicais", style = MaterialTheme.typography.titleMedium)
    Text(if (active) "Sugere e vota nas músicas do convívio." else "Party Mode desativado.")
    val canSuggest = remove != null || "SUGGEST_MUSIC" in snapshot.permissions()
    val canVote = remove != null || "VOTE_MUSIC" in snapshot.permissions()
    if (active && canSuggest) {
        OutlinedTextField(query, { query = it.take(120); results = emptyList(); searched = false }, label = { Text("Pesquisar música ou artista") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        Button(onClick = {
            val requested = query
            search(payload("gathering_id" to gid, "query" to requested)) { reply ->
                if (query == requested) { results = reply.rows("results"); searched = true }
            }
        }, enabled = !busy && query.trim().length >= 2, modifier = Modifier.fillMaxWidth()) { Text("Pesquisar") }
        Text("Catálogo: MusicBrainz", style = MaterialTheme.typography.bodySmall)
        if (searched && results.isEmpty()) Text("Sem resultados. Experimenta outro título.")
        results.forEach { track ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(track.optString("title")); Text(track.optString("artist"), style = MaterialTheme.typography.bodySmall)
                }
                TextButton(onClick = {
                    send(payload("gathering_id" to gid, "action" to "suggest", "title" to track.getString("title"), "artist" to track.optString("artist"))) {
                        results = results.filter { it.optString("id") != track.optString("id") }
                    }
                }, enabled = !busy) { Text("Sugerir") }
            }
        }
        Text("Ou adiciona manualmente", style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(title, { title = it.take(100) }, label = { Text("Música") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        OutlinedTextField(artist, { artist = it.take(100) }, label = { Text("Artista (opcional)") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        Button(onClick = { send(payload("gathering_id" to gid, "action" to "suggest", "title" to title, "artist" to artist)) { title = ""; artist = "" } }, enabled = !busy && title.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("Sugerir música") }
    }
    snapshot.rows("music").forEach { m ->
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp)) {
                Text(m.getString("title"), style = MaterialTheme.typography.titleMedium)
                if (m.optString("artist").isNotBlank()) Text(m.optString("artist"))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("${m.optInt("votes")} votos", modifier = Modifier.weight(1f))
                    TextButton(onClick = { send(payload("gathering_id" to gid, "action" to "vote", "target_id" to m.getString("id"))) {} }, enabled = !busy && active && canVote && m.optInt("voted") == 0) { Text(if (m.optInt("voted") == 1) "Votado" else "Votar") }
                    if (remove != null) TextButton(onClick = { remove(m.getString("id")) }, enabled = !busy) { Text("Remover") }
                }
            }
        }
    }
}

@Composable
fun GuestSocialScreen(model: AdegaViewModel, exit: () -> Unit) {
    var name by remember { mutableStateOf(model.state.identity?.takeIf { it.role == "GUEST" }?.displayName.orEmpty()) }
    var pending by remember { mutableStateOf<JSONObject?>(null) }
    var token by remember { mutableStateOf(model.guestRemoteToken()) }
    var snapshot by remember { mutableStateOf<JSONObject?>(null) }
    var message by remember { mutableStateOf("") }
    val busy = model.state.busy
    fun call(path: String, body: JSONObject? = null, success: (JSONObject) -> Unit) {
        model.socialGuest(path, token, body, success, { msg, ended ->
            message = msg
            if (ended) { token = null; pending = null; snapshot = null }
        })
    }
    fun refresh() {
        if (token != null) call("") { snapshot = it; message = "" }
        else pending?.let { p -> call("/redeem", payload("request_id" to p.getString("request_id"), "handle" to p.getString("handle"))) { result ->
            when (result.getString("state")) {
                "PENDING" -> message = "A aguardar aprovação do anfitrião."
                "REDEEMED" -> { token = result.optString("access_token").takeIf { it.isNotBlank() }; pending = null; message = if (token == null) "Acesso já utilizado. Pede novamente." else "Acesso aprovado." }
                else -> { pending = null; message = "Pedido rejeitado, expirado ou terminado." }
            }
        } }
    }
    val remoteMode = model.state.identity?.role == "GUEST"
    LaunchedEffect(remoteMode) { while (!remoteMode) { if (!model.state.busy) refresh(); delay(4000) } }
    if (remoteMode) {
        val state = model.state
        Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(when { state.control?.inControl == true -> "Tens o comando"; state.control == null -> "Estado por confirmar"; state.control.controller == null -> "Comando disponível"; else -> "Comando ocupado" }, modifier = Modifier.weight(1f))
                TextButton(onClick = model::leaveGuestRemote, enabled = !state.busy) { Text("Voltar") }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                if (state.control?.inControl == true) TextButton(onClick = model::release, enabled = state.canSend) { Text("Libertar") }
                else TextButton(onClick = model::acquire, enabled = state.canAcquire) { Text("Assumir") }
                TextButton(onClick = { model.refresh() }, enabled = !state.busy) { Text("Atualizar") }
            }
            if (state.message.isNotBlank()) Text(state.message)
            RemoteScreen(state, model)
        }
        return
    }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Convidado", style = MaterialTheme.typography.headlineSmall, modifier = Modifier.weight(1f))
            TextButton(onClick = { if (token == null) exit() else call("/guest/logout") { token = null; exit() } }, enabled = !busy) { Text("Sair") }
        }
        if (message.isNotBlank()) Text(message)
        if (token == null && pending == null) {
            Text("Entra no convívio sem utilizar a conta do anfitrião.")
            OutlinedTextField(name, { name = it.take(40) }, label = { Text("O teu nome") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Button(onClick = { call("/request", payload("display_name" to name)) { pending = it; message = "Pedido enviado. Aguarda aprovação." } }, enabled = !busy && name.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("Pedir acesso") }
        } else {
            TextButton(onClick = { refresh() }, enabled = !busy) { Text("Atualizar") }
            if (token != null) snapshot?.let { s ->
                Text(s.optJSONObject("gathering")?.optString("title") ?: "Convívio", style = MaterialTheme.typography.titleLarge)
                if ("REMOTE_CONTROL" in s.permissions()) {
                    Button(onClick = { token?.let { model.enterGuestRemote(it, name) } }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("Abrir comando") }
                }
                if (model.state.error) Text(model.state.message, color = MaterialTheme.colorScheme.error)
                GuestRemotePanel(s, busy) { body -> call("/guest/action", body) { snapshot = it; message = "Comando enviado. Confirma no Acer." } }
                MusicPanel(s, busy, { body, after -> call("/music", body) { snapshot = it; message = ""; after() } },
                    { body, success -> call("/catalog/search", body, success) })
            }
        }
        Text("Acesso temporário. Comando limitado às permissões do anfitrião.", style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun GuestRemotePanel(snapshot: JSONObject, busy: Boolean, send: (JSONObject) -> Unit) {
    val gid = snapshot.optJSONObject("gathering")?.optString("id") ?: return
    val permissions = snapshot.permissions()
    if (permissions.none { it in setOf("VOLUME", "PLAYBACK", "LAUNCH_SAFE_APP") }) return
    val available = snapshot.optBoolean("remote_available")
    val enabled = available && !busy
    fun action(name: String, args: JSONObject = JSONObject()) = send(payload("gathering_id" to gid, "action" to name, "args" to args))
    Text("Comando do convidado", style = MaterialTheme.typography.titleMedium)
    if (!available) Text("O anfitrião tem o comando. Aguarda que o liberte.")
    if ("VOLUME" in permissions) {
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            OutlinedButton(onClick = { action("audio.volume", payload("delta" to -5)) }, enabled = enabled) { Text("− Volume") }
            OutlinedButton(onClick = { action("audio.volume", payload("delta" to 5)) }, enabled = enabled) { Text("+ Volume") }
        }
        TextButton(onClick = { action("audio.mute") }, enabled = enabled) { Text("Silenciar / repor") }
    }
    if ("PLAYBACK" in permissions) {
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            TextButton(onClick = { action("media.transport", payload("operation" to "previous")) }, enabled = enabled) { Text("Anterior") }
            TextButton(onClick = { action("media.transport", payload("operation" to "play_pause")) }, enabled = enabled) { Text("Play/Pause") }
            TextButton(onClick = { action("media.transport", payload("operation" to "next")) }, enabled = enabled) { Text("Seguinte") }
        }
    }
    if ("LAUNCH_SAFE_APP" in permissions) {
        listOf("spotify" to "Spotify", "youtube" to "YouTube", "kodi" to "Kodi").forEach { (id,label) ->
            OutlinedButton(onClick = { action("app.launch", payload("id" to id)) }, enabled = enabled, modifier = Modifier.fillMaxWidth()) { Text("Abrir $label") }
        }
    }
}
