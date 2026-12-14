package pt.adega.mobile.ui

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import org.json.JSONObject
import pt.adega.mobile.R
import pt.adega.mobile.ui.theme.*

internal typealias SendMusic = (JSONObject, () -> Unit) -> Unit

internal typealias SearchCatalog = (JSONObject, (JSONObject) -> Unit) -> Unit

@Composable
internal fun MusicPanel(
    snapshot: JSONObject,
    busy: Boolean,
    send: SendMusic,
    search: SearchCatalog,
    remove: ((String) -> Unit)? = null,
) {
    val gathering = snapshot.optJSONObject("gathering") ?: return
    val gid = gathering.getString("id")
    val active = gathering.optBoolean("party_mode")
    val canSuggest = remove != null || "SUGGEST_MUSIC" in snapshot.permissions()
    val canVote = remove != null || "VOTE_MUSIC" in snapshot.permissions()
    val queue = remember(snapshot) { snapshot.rows("music") }
    var limit by remember(gid) { mutableIntStateOf(6) }
    var removing by remember(gid) { mutableStateOf<String?>(null) }
    Heading("À escuta")
    if (!active) Notice("O modo de festa está desligado. As sugestões e os votos estão em pausa.")
    if (active && canSuggest) key(gid) { Catalog(gid, queue, busy, search, send) }
    Kicker("Sugestões · ${queue.size}")
    if (queue.isEmpty()) Notice("Ainda não há músicas na lista.")
    queue.take(limit).forEach { song ->
        val id = song.getString("id")
        val voted = song.optInt("voted") == 1
        val votes = song.optInt("votes")
        key(id) {
            HorizontalDivider()
            Song(song)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(
                    if (votes == 1) "1 voto" else "$votes votos",
                    Modifier.weight(1f),
                    color = Soft,
                    style = AdegaType.bodySmall,
                )
                if (canVote && active) {
                    if (voted) Text("Votaste", color = Ready, style = AdegaType.labelMedium)
                    else
                        TextButton(
                            enabled = !busy,
                            onClick = {
                                send(
                                    payload(
                                        "gathering_id" to gid,
                                        "action" to "vote",
                                        "target_id" to id,
                                    )
                                ) {}
                            },
                        ) {
                            Text("Votar")
                        }
                }
                if (remove != null)
                    IconButton(onClick = { removing = id }, enabled = !busy) {
                        Mark(R.drawable.ic_x, "Remover ${song.optString("title")}", Danger)
                    }
            }
        }
    }
    if (limit < queue.size) TextButton({ limit += 6 }) { Text("Mostrar mais músicas") }
    if (remove != null)
        queue
            .firstOrNull { it.optString("id") == removing }
            ?.let { song ->
                Confirm(
                    "Retirar da lista?",
                    song.getString("title"),
                    "Retirar",
                    busy,
                    { removing = null },
                ) {
                    remove(song.getString("id"))
                }
            }
}

@Composable
private fun Catalog(
    gid: String,
    queue: List<JSONObject>,
    busy: Boolean,
    search: SearchCatalog,
    send: SendMusic,
) {
    var manual by remember { mutableStateOf(false) }
    var title by remember { mutableStateOf("") }
    var artist by remember { mutableStateOf("") }
    var query by remember { mutableStateOf("") }
    var results by remember { mutableStateOf<List<JSONObject>?>(null) }
    var searching by remember { mutableStateOf(false) }
    var added by remember { mutableStateOf("") }
    val focus = LocalFocusManager.current
    LaunchedEffect(busy) { if (!busy) searching = false }
    fun submit() {
        val requested = query
        if (busy || requested.trim().length < 2) return
        focus.clearFocus()
        added = ""
        searching = true
        results = null
        search(payload("gathering_id" to gid, "query" to requested.trim())) { reply ->
            searching = false
            if (requested == query) results = reply.rows("results")
        }
    }
    fun suggest(track: String, byArtist: String) {
        added = ""
        send(
            payload(
                "gathering_id" to gid,
                "action" to "suggest",
                "title" to track,
                "artist" to byArtist,
            )
        ) {
            added = "Na lista · $track"
            if (manual) {
                title = ""
                artist = ""
                manual = false
            }
            focus.clearFocus()
        }
    }
    OutlinedTextField(
        query,
        {
            query = it.take(120)
            results = null
            added = ""
        },
        Modifier.fillMaxWidth(),
        singleLine = true,
        shape = Design.radius,
        label = { Text("Música ou artista") },
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
        keyboardActions = KeyboardActions(onSearch = { submit() }),
        trailingIcon = {
            IconButton({ submit() }, enabled = !busy && query.trim().length >= 2) {
                Mark(R.drawable.ic_search, "Pesquisar no MusicBrainz")
            }
        },
    )
    if (searching && busy) LinearProgressIndicator(Modifier.fillMaxWidth())
    Text("Catálogo · MusicBrainz", style = AdegaType.bodySmall, color = Soft)
    Notice(added)
    results?.let { tracks ->
        if (tracks.isEmpty()) Notice("Sem resultados. Experimenta outro título ou adiciona à mão.")
        tracks.forEach { track ->
            val t = track.optString("title")
            val a = track.optString("artist")
            val exists =
                queue.any {
                    it.optString("title").equals(t, true) && it.optString("artist").equals(a, true)
                }
            key(track.optString("id")) {
                Entrance {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Song(track, Modifier.weight(1f))
                        if (exists) Mark(R.drawable.ic_check, "Já está na lista", Ready)
                        else
                            IconButton({ suggest(t, a) }, enabled = !busy) {
                                Mark(R.drawable.ic_plus, "Sugerir $t", Gold)
                            }
                    }
                }
            }
        }
    }
    TextButton(onClick = { manual = !manual }, enabled = !busy) {
        Text(if (manual) "Ocultar formulário" else "Adicionar manualmente")
    }
    AnimatedVisibility(manual) {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                title,
                { title = it.take(100) },
                Modifier.fillMaxWidth(),
                enabled = !busy,
                label = { Text("Música") },
                singleLine = true,
            )
            OutlinedTextField(
                artist,
                { artist = it.take(100) },
                Modifier.fillMaxWidth(),
                enabled = !busy,
                label = { Text("Artista (opcional)") },
                singleLine = true,
            )
            Primary("Sugerir música", !busy && title.isNotBlank()) { suggest(title, artist) }
        }
    }
}

@Composable
private fun Song(song: JSONObject, modifier: Modifier = Modifier) {
    Row(
        modifier,
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Box(
            Modifier.size(44.dp).background(Raised, CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Mark(R.drawable.ic_disc3, color = Gold, size = 28.dp)
        }
        Column(Modifier.weight(1f)) {
            Text(song.optString("title"), style = AdegaType.titleSmall)
            val artist = song.optString("artist")
            if (artist.isNotBlank()) Text(artist, style = AdegaType.bodySmall, color = Soft)
        }
    }
}
