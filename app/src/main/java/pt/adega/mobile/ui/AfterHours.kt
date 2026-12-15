package pt.adega.mobile.ui

import android.annotation.SuppressLint
import android.net.Uri
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import java.io.ByteArrayInputStream

internal const val PARTY = "https://adega-connect.duckdns.org:9445/after/"
internal fun partyCode(code: String): String? =
    code.takeIf { it.startsWith("$PARTY#") && it.substringAfter('#').matches(Regex("[0-9]{6}")) }

private fun allowed(uri: Uri): Boolean =
    uri.scheme == "https" && uri.encodedAuthority == "adega-connect.duckdns.org:9445" &&
        uri.query == null && uri.encodedPath in setOf("/after/", "/after/play.js", "/after/party.css",
            "/api/party/catalog", "/api/party/join", "/api/party/answer", "/api/party/state", "/arch.svg")

/** Player surface only. No Core token, JS bridge, file access or certificate exceptions. */
@SuppressLint("SetJavaScriptEnabled")
@Composable
internal fun AfterHours(close: () -> Unit) {
    BackHandler { close() }
    val context = LocalContext.current
    var target by remember { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        TextButton(onClick = close) { Text("‹  Voltar à ADEGA") }
        if (error.isNotEmpty()) Notice(error, true)
        val url = target
        if (url == null) {
            Spacer(Modifier.height(24.dp))
            Feature("After Hours", "ADEGA Originals · Junta-te à partida na televisão.", true)
            Spacer(Modifier.height(24.dp))
            Primary("Entrar com PIN", true) { target = PARTY; error = "" }
            ScanButton(true) {
                target = partyCode(it)
                error = if (target == null) "Usa o QR da sala After Hours." else ""
            }
        } else {
            val view = remember(url) {
                WebView(context).apply {
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.allowFileAccess = false
                    settings.allowContentAccess = false
                    settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    settings.cacheMode = android.webkit.WebSettings.LOAD_NO_CACHE
                    setBackgroundColor(0xff1c1410.toInt())
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                            if (r.isForMainFrame && r.url.toString() == PARTY.removeSuffix("after/")) close()
                            return !allowed(r.url)
                        }
                        override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse? =
                            if (allowed(r.url)) null else WebResourceResponse("text/plain", "utf-8", ByteArrayInputStream(byteArrayOf()))
                        override fun onReceivedError(v: WebView, r: WebResourceRequest, e: android.webkit.WebResourceError) {
                            if (r.isForMainFrame) {
                                error = "Não foi possível abrir o jogo. Confirma o Wi-Fi e a ligação local."
                                target = null
                            }
                        }
                    }
                    loadUrl(url)
                }
            }
            AndroidView(factory = { view }, modifier = Modifier.fillMaxSize())
            DisposableEffect(view) { onDispose { view.stopLoading(); view.destroy() } }
        }
    }
}
