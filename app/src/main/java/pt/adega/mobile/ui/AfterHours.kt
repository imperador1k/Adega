package pt.adega.mobile.ui

import android.annotation.SuppressLint
import android.graphics.Bitmap
import android.net.Uri
import android.net.http.SslError
import android.webkit.RenderProcessGoneDetail
import android.webkit.SslErrorHandler
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import java.io.ByteArrayInputStream
import kotlinx.coroutines.delay

internal const val PARTY = "https://adega-connect.duckdns.org:9445/after/"
internal const val PARTY_TIMEOUT_MS = 15_000L
internal fun partyCode(code: String): String? =
    code.takeIf { it.startsWith("$PARTY#") && it.substringAfter('#').matches(Regex("[0-9]{6}")) }

private fun allowed(uri: Uri): Boolean =
    uri.scheme == "https" && uri.encodedAuthority == "adega-connect.duckdns.org:9445" &&
        uri.query == null && uri.encodedPath in setOf("/after/", "/after/play.js", "/after/party.css",
            "/api/party/catalog", "/api/party/join", "/api/party/answer", "/api/party/state", "/arch.svg")

private fun playerPage(uri: Uri): Boolean = allowed(uri) && uri.encodedPath == "/after/"
private fun essential(request: WebResourceRequest): Boolean =
    request.isForMainFrame || (allowed(request.url) &&
        request.url.encodedPath in setOf("/after/play.js", "/after/party.css"))

internal enum class PartyPhase { Loading, Ready, Failed }

internal class PartyPageState {
    var phase by mutableStateOf(PartyPhase.Loading)
        private set
    var message by mutableStateOf("")
        private set
    var navigation by mutableIntStateOf(0)
        private set
    var active = true
        private set
    var rendererGone = false
        private set

    fun start() {
        if (!active || phase == PartyPhase.Failed) return
        phase = PartyPhase.Loading
        navigation++
    }

    fun ready(expected: Int) {
        if (active && phase == PartyPhase.Loading && expected == navigation) phase = PartyPhase.Ready
    }

    fun fail(reason: String) {
        if (!active || phase == PartyPhase.Failed) return
        message = reason
        phase = PartyPhase.Failed
    }

    fun timeout(expected: Int) {
        if (phase == PartyPhase.Loading && navigation == expected)
            fail("O jogo demorou demasiado a responder. Confirma o Wi-Fi, o DNS e o servidor da ADEGA.")
    }

    fun rendererFailed() {
        rendererGone = true
        fail("O navegador interno deixou de responder. Tenta novamente.")
    }

    fun dispose() { active = false }
}

/** Player surface only. No Core token, JS bridge, file access or certificate exceptions. */
@Composable
internal fun AfterHours(model: AdegaViewModel, close: () -> Unit) {
    var managing by remember { mutableStateOf(false) }
    val owner = model.partyOwner()
    var target by remember { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf("") }
    var attempt by remember { mutableIntStateOf(0) }

    fun back() {
        if (target != null) {
            managing = false
            target = null
            error = ""
        } else close()
    }
    BackHandler { back() }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        TextButton(onClick = { back() }) {
            Text(if (target == null) "‹  Voltar à ADEGA" else "‹  Voltar ao After Hours")
        }
        if (error.isNotEmpty()) Notice(error, true)
        val url = target
        if (url == null) {
            Column(Modifier.verticalScroll(rememberScrollState()),verticalArrangement=Arrangement.spacedBy(12.dp)) {
            Spacer(Modifier.height(24.dp))
            Feature("After Hours", "ADEGA Originals · Junta-te à partida na televisão.", true)

            Notice(if(model.state.control!=null) "Ligado à ADEGA" else "Liga-te ao Wi-Fi da ADEGA.")
            var help by remember { mutableStateOf(false) }

            if (owner != null) Primary("Criar ou gerir partida", true) { managing = true; target = PARTY }
            Primary("Jogador · Entrar com PIN", true) { target = PARTY; error = "" }
            TextButton({help=!help}){Text("Como jogar")}
            if(help) Notice("Lê o QR da televisão ou introduz os seis algarismos. Escolhe uma alcunha e uma mascote. Segue as pistas na TV e responde aqui. Podes passar sem perder pontos.")
            ScanButton(true) {
                target = partyCode(it)
                error = if (target == null) "Usa o QR da sala After Hours." else ""
            }
            }
        } else {
            val direct = remember(url, managing) { managing || model.hasPartyAddress() }
            if (direct) {
                if (managing && owner == null) Notice("Volta a iniciar sessão como proprietário.", true)
                else key(url, managing, owner, model.lanAddress) { LocalParty(model, model.lanAddress, url.substringAfter("#", ""), if (managing) owner else null) }
                return@Column
            }
            key(url, attempt) {
                PartyPlayer(url, Modifier.weight(1f), retry = { attempt++ }, close = close,
                    back = { target = null; error = "" })
            }
        }
    }
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
private fun PartyPlayer(url: String, modifier: Modifier, retry: () -> Unit, close: () -> Unit, back: () -> Unit) {
    val state = remember { PartyPageState() }
    val currentClose by rememberUpdatedState(close)
    val navigation = state.navigation
    LaunchedEffect(state, navigation, state.phase) {
        if (state.phase == PartyPhase.Loading) {
            delay(PARTY_TIMEOUT_MS)
            state.timeout(navigation)
        }
    }
    Box(modifier.fillMaxWidth()) {
        if (state.phase != PartyPhase.Failed) {
            AndroidView(
                factory = { context ->
                    WebView(context).apply {
                        settings.javaScriptEnabled = true
                        settings.domStorageEnabled = true
                        settings.allowFileAccess = false
                        settings.allowContentAccess = false
                        settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
                        settings.cacheMode = android.webkit.WebSettings.LOAD_NO_CACHE
                        setBackgroundColor(0xff1c1410.toInt())
                        alpha = 0f
                        webViewClient = object : WebViewClient() {
                            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                                if (r.isForMainFrame && r.url.toString() == PARTY.removeSuffix("after/")) {
                                    currentClose()
                                    return true
                                }
                                val permitted = if (r.isForMainFrame) playerPage(r.url) else allowed(r.url)
                                if (!permitted && r.isForMainFrame)
                                    state.fail("O jogo tentou abrir um endereço não permitido.")
                                return !permitted
                            }

                            override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse? =
                                if (allowed(r.url)) null else WebResourceResponse("text/plain", "utf-8", ByteArrayInputStream(byteArrayOf()))

                            override fun onPageStarted(v: WebView, address: String, favicon: Bitmap?) {
                                if (playerPage(Uri.parse(address))) state.start()
                                else state.fail("O endereço do jogo não é válido.")
                            }

                            override fun onPageFinished(v: WebView, address: String) {
                                if (!playerPage(Uri.parse(address))) return
                                val expected = state.navigation
                                // Reveal only once the real player UI (or its own error message)
                                // has been rendered. A successful HTML load alone is insufficient.
                                fun probe() {
                                    if (!state.active || state.phase != PartyPhase.Loading ||
                                        state.navigation != expected || state.rendererGone) return
                                    v.evaluateJavascript(
                                        "(function(){var s=document.getElementById('stage');return !!(s && s.childElementCount>0);})()"
                                    ) { result ->
                                        if (!state.active || state.phase != PartyPhase.Loading ||
                                            state.navigation != expected || state.rendererGone) return@evaluateJavascript
                                        if (result == "true") state.ready(expected)
                                        else v.postDelayed({ probe() }, 250L)
                                    }
                                }
                                probe()
                            }

                            override fun onReceivedError(v: WebView, r: WebResourceRequest, e: WebResourceError) {
                                if (essential(r)) state.fail(
                                    if (e.errorCode == ERROR_FAILED_SSL_HANDSHAKE)
                                        "Não foi possível validar a ligação HTTPS da ADEGA."
                                    else "Não foi possível abrir o jogo. Liga-te ao Wi-Fi da ADEGA e confirma que o Acer está ligado."
                                )
                            }

                            override fun onReceivedHttpError(v: WebView, r: WebResourceRequest, e: WebResourceResponse) {
                                if (essential(r)) state.fail("O servidor do jogo devolveu um erro (HTTP ${e.statusCode}). Confirma se o After Hours está instalado.")
                            }

                            override fun onReceivedSslError(v: WebView, handler: SslErrorHandler, e: SslError) {
                                handler.cancel()
                                state.fail("O certificado HTTPS da ADEGA não é válido para este dispositivo. Não é seguro continuar.")
                            }

                            override fun onRenderProcessGone(v: WebView, detail: RenderProcessGoneDetail): Boolean {
                                state.rendererFailed()
                                return true
                            }
                        }
                        loadUrl(url)
                    }
                },
                modifier = Modifier.matchParentSize(),
                onReset = null,
                onRelease = { view ->
                    state.dispose()
                    if (!state.rendererGone) view.stopLoading()
                    view.destroy()
                },
                update = { it.alpha = if (state.phase == PartyPhase.Ready) 1f else 0f }
            )
        }
        if (state.phase != PartyPhase.Ready) {
            Column(
                Modifier.fillMaxSize().padding(16.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                if (state.phase == PartyPhase.Loading) {
                    CircularProgressIndicator()
                    Spacer(Modifier.height(20.dp))
                    Text("A ligar à ADEGA…", style = MaterialTheme.typography.titleLarge)
                    Spacer(Modifier.height(12.dp))
                    Text("A verificar o servidor local. A ligação pode demorar alguns segundos.")
                    Spacer(Modifier.height(24.dp))
                    OutlinedButton(onClick = back) { Text("Cancelar") }
                } else {
                    Text("After Hours indisponível", style = MaterialTheme.typography.titleLarge)
                    Spacer(Modifier.height(12.dp))
                    Notice(state.message, true)
                    Spacer(Modifier.height(24.dp))
                    Primary("Tentar novamente", true, retry)
                    OutlinedButton(onClick = back) { Text("Voltar aos jogos") }
                }
            }
        }
    }
}
