package pt.adega.mobile.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay
import org.json.JSONObject
import pt.adega.mobile.R
import pt.adega.mobile.ui.theme.*

// Snapshots are read-only after delivery. JSONObject itself compares by reference.
internal fun socialSnapshot() =
    mutableStateOf<JSONObject?>(
        null,
        object : SnapshotMutationPolicy<JSONObject?> {
            override fun equivalent(a: JSONObject?, b: JSONObject?) =
                a === b || (a != null && b != null && a.toString() == b.toString())
        },
    )

internal fun JSONObject.rows(key: String): List<JSONObject> {
    val array = optJSONArray(key) ?: return emptyList()
    return (0 until array.length()).mapNotNull { array.optJSONObject(it) }
}

internal fun JSONObject.permissions(): Set<String> {
    val array = optJSONArray("permissions") ?: return emptySet()
    return (0 until array.length()).map { array.optString(it) }.toSet()
}

private val delegatedPermissions =
    listOf(
        "VOLUME" to "Volume e silêncio",
        "PLAYBACK" to "Reprodução e faixas",
        "LAUNCH_SAFE_APP" to "Abrir Spotify, YouTube e Kodi",
        "SUGGEST_MUSIC" to "Sugerir músicas",
        "VOTE_MUSIC" to "Votar em músicas",
        "REMOTE_CONTROL" to "Touchpad e teclado (pessoa de confiança)",
    )

internal fun payload(vararg entries: Pair<String, Any>): JSONObject =
    JSONObject().apply { entries.forEach { (key, value) -> put(key, value) } }

@Composable
fun HostSocialScreen(model: AdegaViewModel) {
    var snapshot by remember { socialSnapshot() }
    var syncError by remember { mutableStateOf("") }
    var message by remember { mutableStateOf("") }
    var title by remember { mutableStateOf("") }
    var revoke by remember { mutableStateOf<String?>(null) }
    var endConfirm by remember { mutableStateOf(false) }
    var editingGuest by remember { mutableStateOf<String?>(null) }
    val busy = model.state.busy
    fun call(
        path: String,
        body: JSONObject? = null,
        poll: Boolean = false,
        after: () -> Unit = {},
    ) {
        model.socialHost(
            path,
            body,
            {
                snapshot = it
                syncError = ""
                if (!poll) message = ""
                after()
            },
            { if (poll) syncError = it else message = it },
            poll,
        )
    }
    fun refresh() = call("")
    val g = snapshot?.optJSONObject("gathering")
    fun host(action: String, target: String? = null, enabled: Boolean? = null) {
        val gid = g?.optString("id") ?: return
        val body = payload("gathering_id" to gid, "action" to action)
        target?.let { body.put("target_id", it) }
        enabled?.let { body.put("enabled", it) }
        call("/host", body)
    }
    // Poll only while this tab is visible; one request at a time through the existing worker.
    LaunchedEffect(model.foreground) {
        while (model.foreground && model.connection.secure) {
            model.awaitSocialSlot()
            call("", poll = true)
            delay(5000)
        }
    }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Convívio", style = AdegaType.headlineMedium, modifier = Modifier.weight(1f))
        TextButton(onClick = { refresh() }, enabled = !busy && model.connection.secure) {
            Text("Atualizar")
        }
    }
    if (!model.connection.secure) {
        Text("A área social requer a ligação Wi-Fi segura.")
        return
    }
    if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.error)
    Notice(syncError, true)
    if (snapshot == null) {
        if (message.isBlank() && syncError.isBlank())
            LinearProgressIndicator(Modifier.fillMaxWidth())
        return
    }
    if (g == null) {
        Feature(
            "Junta os amigos",
            "Cria um convívio para receber convidados e partilhar sugestões musicais.",
            branded = true,
        )
        Kicker("Novo convívio")
        OutlinedTextField(
            title,
            { title = it.take(80) },
            label = { Text("Nome do convívio") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        Button(
            onClick = { call("/start", payload("title" to title)) { title = "" } },
            enabled = !busy && title.isNotBlank(),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Text("Iniciar convívio")
        }
        return
    }
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(g.getString("title"), style = MaterialTheme.typography.titleLarge)
            Notice(
                "Convidados · ${snapshot?.rows("guests")?.size ?: 0}     Pedidos · ${snapshot?.rows("requests")?.size ?: 0}"
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Modo de festa", modifier = Modifier.weight(1f))
                Switch(
                    checked = g.optBoolean("party_mode"),
                    onCheckedChange = { host("party", enabled = it) },
                    enabled = !busy,
                )
            }
            Text(
                "Ativa o modo de festa para abrir as sugestões e a votação.",
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
    Kicker("Pedidos de acesso")
    val requests = snapshot?.rows("requests").orEmpty()
    if (requests.isEmpty()) Notice("Sem pedidos pendentes.")
    requests.forEach { r ->
        key(r.getString("id")) {
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp)) {
                    Text(r.getString("display_name"))
                    if (r.getString("state") == "PENDING")
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(
                                onClick = { host("approve", r.getString("id")) },
                                enabled = !busy,
                            ) {
                                Text("Aprovar")
                            }
                            OutlinedButton(
                                onClick = { host("reject", r.getString("id")) },
                                enabled = !busy,
                            ) {
                                Text("Rejeitar")
                            }
                        }
                    else Text("Aprovado · aguarda entrada do convidado")
                }
            }
        }
    }
    Kicker("Convidados")
    val guests = snapshot?.rows("guests").orEmpty()
    if (guests.isEmpty()) Notice("Ainda ninguém entrou.")
    guests.forEach { guest ->
        key(guest.getString("id")) {
            val id = guest.getString("id")
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Box(
                    Modifier.size(44.dp).background(Raised, CircleShape),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        guest.getString("display_name").take(1).uppercase(),
                        style = AdegaType.titleMedium,
                        color = Gold,
                    )
                }
                Text(guest.getString("display_name"), Modifier.weight(1f))
                TextButton(onClick = { editingGuest = id }, enabled = !busy) { Text("Gerir") }
            }
        }
    }
    guests
        .firstOrNull { it.optString("id") == revoke }
        ?.let { guest ->
            Confirm(
                "Revogar acesso?",
                guest.getString("display_name") + " vai perder o acesso a este convívio.",
                "Revogar",
                busy,
                { revoke = null },
            ) {
                host("revoke", guest.getString("id"))
            }
        }
    val selectedGuest = guests.firstOrNull { it.optString("id") == editingGuest }
    if (selectedGuest != null)
        AlertDialog(
            onDismissRequest = { editingGuest = null },
            title = { Text("Permissões: " + selectedGuest.optString("display_name")) },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    delegatedPermissions
                        .filter {
                            it.first != "REMOTE_CONTROL" ||
                                snapshot?.optBoolean("guest_remote_supported") == true
                        }
                        .forEach { (permission, label) ->
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Checkbox(
                                    checked = permission in selectedGuest.permissions(),
                                    enabled = !busy,
                                    onCheckedChange = { enabled ->
                                        call(
                                            "/host",
                                            payload(
                                                "gathering_id" to g.getString("id"),
                                                "action" to "permission",
                                                "target_id" to selectedGuest.getString("id"),
                                                "permission" to permission,
                                                "enabled" to enabled,
                                            ),
                                        )
                                    },
                                )
                                Text(label)
                            }
                        }
                    Text(
                        "O comando completo permite interagir com as aplicações e a sessão Linux restrita. Autoriza apenas pessoas de confiança.",
                        style = MaterialTheme.typography.bodySmall,
                    )
                    if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.error)
                }
            },
            dismissButton = {
                TextButton(
                    onClick = {
                        revoke = editingGuest
                        editingGuest = null
                    },
                    enabled = !busy,
                ) {
                    Text("Revogar acesso", color = Danger)
                }
            },
            confirmButton = { TextButton(onClick = { editingGuest = null }) { Text("Fechar") } },
        )
    HorizontalDivider()
    MusicPanel(
        snapshot!!,
        busy,
        { body, after -> call("/music", body, after = after) },
        { body, success -> model.socialHost("/catalog/search", body, success, { message = it }) },
        { host("remove_music", it) },
    )
    OutlinedButton(
        onClick = { endConfirm = true },
        enabled = !busy,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Text("Terminar convívio")
    }
    if (endConfirm)
        AlertDialog(
            onDismissRequest = { endConfirm = false },
            title = { Text("Terminar convívio?") },
            text = { Text("Todos os acessos de convidados deste convívio serão revogados.") },
            confirmButton = {
                TextButton(
                    onClick = {
                        endConfirm = false
                        host("end")
                    },
                    enabled = !busy,
                ) {
                    Text("Terminar")
                }
            },
            dismissButton = { TextButton(onClick = { endConfirm = false }) { Text("Cancelar") } },
        )
}

@Composable
internal fun GuestSocialScreen(model: AdegaViewModel, visit: GuestVisit, exit: () -> Unit) {
    var name by visit.name
    var pending by visit.pending
    var token by visit.token
    var snapshot by visit.snapshot
    var message by visit.message
    var syncError by visit.syncError
    val busy = model.state.busy
    fun call(
        path: String,
        body: JSONObject? = null,
        poll: Boolean = false,
        success: (JSONObject) -> Unit,
    ) {
        model.socialGuest(
            path,
            token,
            body,
            {
                syncError = ""
                success(it)
            },
            { msg, ended ->
                if (poll && !ended) syncError = msg
                else {
                    syncError = ""
                    message = msg
                }
                if (ended) {
                    token = null
                    pending = null
                    snapshot = null
                }
            },
            poll,
        )
    }
    fun refresh(poll: Boolean = false) {
        if (token != null)
            call("", poll = poll) {
                snapshot = it
                if (!poll) message = ""
            }
        else
            pending?.let { p ->
                call(
                    "/redeem",
                    payload(
                        "request_id" to p.getString("request_id"),
                        "handle" to p.getString("handle"),
                    ),
                    poll = poll,
                ) { result ->
                    when (result.getString("state")) {
                        "PENDING" -> message = "A aguardar aprovação do anfitrião."
                        "REDEEMED" -> {
                            token = result.optString("access_token").takeIf { it.isNotBlank() }
                            pending = null
                            message =
                                if (token == null) "Acesso já utilizado. Pede novamente."
                                else "Acesso aprovado."
                        }
                        else -> {
                            pending = null
                            message =
                                when (result.optString("state")) {
                                    "REJECTED" -> "O anfitrião recusou o pedido."
                                    "EXPIRED" -> "O pedido expirou. Podes pedir acesso novamente."
                                    "INVALIDATED" -> "O convívio terminou."
                                    else -> "Pedido indisponível. Volta a pedir acesso."
                                }
                        }
                    }
                }
            }
    }
    val remoteMode = model.state.identity?.role == "GUEST"
    LaunchedEffect(remoteMode, model.foreground) {
        while (!remoteMode && model.foreground) {
            model.awaitSocialSlot()
            if (model.state.identity == null && model.guestVisit === visit) refresh(poll = true)
            delay(4000)
        }
    }
    BackHandler(remoteMode || token == null) {
        if (!busy) {
            if (remoteMode) model.leaveGuestRemote() else exit()
        }
    }
    if (remoteMode) {
        val state = model.state
        Column(Modifier.fillMaxSize()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = model::leaveGuestRemote, enabled = !busy) {
                    Mark(R.drawable.ic_arrowleft, "Voltar ao convívio")
                }
                ControlBar(state, model)
            }
            if (state.error) Message(state)
            RemoteScreen(state, model)
        }
        return
    }
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                if (token == null) "Convidado" else "Olá, $name",
                style = AdegaType.headlineMedium,
                modifier = Modifier.weight(1f),
            )
            TextButton(
                onClick = {
                    if (token == null) exit()
                    else
                        call("/guest/logout") {
                            token = null
                            exit()
                        }
                },
                enabled = !busy,
            ) {
                Text("Sair")
            }
        }
        if (message.isNotBlank()) Notice(message)
        Notice(syncError, true)
        if (pending != null) {
            Heading("À espera do anfitrião")
            LinearProgressIndicator(Modifier.fillMaxWidth())
            Notice(
                "A aprovação aparece aqui automaticamente. Se saíres, o pedido continua válido até expirar."
            )
        }
        if (token == null && pending == null) {
            Feature(
                "Entra no convívio",
                "Diz-nos como te chamas. Não precisas de criar conta.",
                branded = true,
            )
            OutlinedTextField(
                name,
                { name = it.take(40) },
                label = { Text("O teu nome") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Primary("Pedir acesso", !busy && name.isNotBlank()) {
                call("/request", payload("display_name" to name.trim())) {
                    pending = it
                    message = "Pedido enviado. Aguarda aprovação."
                }
            }
        } else {
            TextButton(onClick = { refresh() }, enabled = !busy) { Text("Atualizar") }
            if (token != null)
                snapshot?.let { s ->
                    Text(
                        s.optJSONObject("gathering")?.optString("title") ?: "Convívio",
                        style = MaterialTheme.typography.titleLarge,
                    )
                    val allowed =
                        delegatedPermissions
                            .filter { it.first in s.permissions() }
                            .map { it.second.substringBefore(" (") }
                    Notice(
                        if (allowed.isEmpty()) "Sem permissões adicionais."
                        else "Podes usar · " + allowed.joinToString(" · ")
                    )
                    if ("REMOTE_CONTROL" in s.permissions()) {
                        Button(
                            onClick = { token?.let { model.enterGuestRemote(it, name) } },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text("Abrir comando")
                        }
                    }
                    if (model.state.error)
                        Text(model.state.message, color = MaterialTheme.colorScheme.error)
                    GuestRemotePanel(s, busy) { body ->
                        call("/guest/action", body) {
                            snapshot = it
                            message = "Comando enviado. Confirma na televisão."
                        }
                    }
                    MusicPanel(
                        s,
                        busy,
                        { body, after ->
                            call("/music", body) {
                                snapshot = it
                                message = ""
                                after()
                            }
                        },
                        { body, success -> call("/catalog/search", body, success = success) },
                    )
                }
        }
        Notice("Acesso temporário. O anfitrião decide que funções podes utilizar.")
    }
}

@Composable
private fun GuestRemotePanel(snapshot: JSONObject, busy: Boolean, send: (JSONObject) -> Unit) {
    val gid = snapshot.optJSONObject("gathering")?.optString("id") ?: return
    val permissions = snapshot.permissions()
    if (permissions.none { it in setOf("VOLUME", "PLAYBACK", "LAUNCH_SAFE_APP") }) return
    val available = snapshot.optBoolean("remote_available")
    val enabled = available && !busy
    fun action(name: String, args: JSONObject = JSONObject()) =
        send(payload("gathering_id" to gid, "action" to name, "args" to args))
    Text("Comando do convidado", style = MaterialTheme.typography.titleMedium)
    if (!available) Text("O anfitrião tem o comando. Aguarda que o liberte.")
    AudioKeys(enabled, "VOLUME" in permissions, "PLAYBACK" in permissions, ::action)
    if ("LAUNCH_SAFE_APP" in permissions) {
        listOf("spotify" to "Spotify", "youtube" to "YouTube", "kodi" to "Kodi").forEach {
            (id, label) ->
            OutlinedButton(
                onClick = { action("app.launch", payload("id" to id)) },
                enabled = enabled,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Abrir $label")
            }
        }
    }
}
