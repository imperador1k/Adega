package pt.adega.mobile.data

import org.json.JSONObject
import okhttp3.Dns
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okio.BufferedSink
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.MediaType.Companion.toMediaType
import java.net.InetAddress
import java.net.UnknownHostException
import java.util.concurrent.TimeUnit
import pt.adega.mobile.BuildConfig
import pt.adega.mobile.domain.LanAddress
import pt.adega.mobile.domain.ControlState
import pt.adega.mobile.domain.Controller
import pt.adega.mobile.domain.Identity
import pt.adega.mobile.domain.PilotProtocol
import pt.adega.mobile.domain.PilotConnection
import java.net.HttpURLConnection
import java.net.URL

// HTTPS no Wi-Fi. Transportes de diagnóstico apenas na variante debug.
class ApiFailure(val status: Int, val code: String, val activeSessionId: String? = null) : Exception(code)
class LoginResult(val token: String, val identity: Identity, val trusted: TrustedSession? = null)
class AdegaRepository(connection: PilotConnection = if (BuildConfig.DEBUG) PilotConnection.EMULATOR else PilotConnection.WIFI, address: String = LanAddress.DEFAULT) : SessionApi {
    init { require(BuildConfig.DEBUG || connection == PilotConnection.WIFI) }
    private val secure = connection.secure
    private val base = connection.baseUrl
    private val dns = if (secure) object : Dns {
        override fun lookup(hostname: String): List<InetAddress> {
            if (hostname != connection.host) throw UnknownHostException(hostname)
            val bytes = LanAddress.parse(address) ?: throw UnknownHostException("Invalid ADEGA address")
            return listOf(InetAddress.getByAddress(bytes))
        }
    } else Dns.SYSTEM
    private val https = OkHttpClient.Builder().dns(dns).proxy(java.net.Proxy.NO_PROXY)
        .connectTimeout(4, TimeUnit.SECONDS).readTimeout(5, TimeUnit.SECONDS)
        .retryOnConnectionFailure(false).followRedirects(false).followSslRedirects(false).build()
    private val input = InputSocket(connection.inputUrl, dns)
    private val deviceLabel = "Android ${connection.label}"
    override fun closeInput() = input.close()

    private fun request(path: String, method: String = "GET", token: String? = null, body: JSONObject? = null): JSONObject {
        if (secure) {
            val builder = Request.Builder().url(base + path).header("Accept", "application/json")
            token?.let { builder.header("Authorization", "Bearer $it") }
            val payload = if (method == "GET") null else (body?.toString() ?: "").toRequestBody("application/json; charset=utf-8".toMediaType())
            // OkHttp can follow a 503 with Retry-After: 0 even with connection retries off.
            val once = payload?.let { body ->
                object : RequestBody() {
                    override fun contentType() = body.contentType()
                    override fun contentLength() = body.contentLength()
                    override fun writeTo(sink: BufferedSink) = body.writeTo(sink)
                    override fun isOneShot() = true
                }
            }
            https.newCall(builder.method(method, once).build()).execute().use { response ->
                val status = response.code
                if (status == 204) return JSONObject()
                val raw = response.body?.string().orEmpty()
                if (!response.isSuccessful) {
                    val error = runCatching { JSONObject(raw).optJSONObject("error") }.getOrNull()
                    throw ApiFailure(status, error?.optString("code")?.takeIf { it.isNotBlank() } ?: "HTTP_$status",
                        error?.optString("active_session_id")?.takeIf { it.isNotBlank() })
                }
                return JSONObject(raw)
            }
        }
        val connection = URL(base + path).openConnection(java.net.Proxy.NO_PROXY) as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 4000
            connection.readTimeout = 5000
            connection.instanceFollowRedirects = false
            connection.useCaches = false
            connection.setRequestProperty("Accept", "application/json")
            token?.let { connection.setRequestProperty("Authorization", "Bearer $it") }
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                val payload = body.toString().toByteArray(Charsets.UTF_8)
                connection.setFixedLengthStreamingMode(payload.size)
                connection.outputStream.use { it.write(payload) }
            }
            val status = connection.responseCode
            if (status == 204) return JSONObject()
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (status !in 200..299) {
                val error = runCatching { JSONObject(raw).optJSONObject("error") }.getOrNull()
                throw ApiFailure(status, error?.optString("code")?.takeIf { it.isNotBlank() } ?: "HTTP_$status",
                    error?.optString("active_session_id")?.takeIf { it.isNotBlank() })
            }
            return JSONObject(raw)
        } finally { connection.disconnect() }
    }

    fun checkPilot() {
        val health = request("/health")
        if (health.optString("input_transport") != "websocket" || !PilotProtocol.healthMatches(health.optString("status"), health.optString("version"), health.optString("mode"), health.optString("scope")))
            throw ApiFailure(0, "UNSUPPORTED_SERVER")
    }

    override fun verifyKiosk() {
        check(secure)
        checkPilot()
        val health = request("/kiosk/health")
        if (health.optString("status") != "ok" || health.optString("target") != "adega-kiosk" || !health.optBoolean("bridge"))
            throw ApiFailure(0, "UNSUPPORTED_SERVER")
    }

    override fun login(account: String, password: String, replaceSessionId: String?): LoginResult {
        checkPilot()
        val body = JSONObject().put("account", account).put("password", password).put("device_label", deviceLabel)
        replaceSessionId?.let { body.put("replace_session_id", it) }
        val response = request("/auth/login", "POST", body = body)
        return parseLogin(response)
    }

    private fun parseLogin(response: JSONObject): LoginResult {
        val token = response.getString("access_token")
        val trusted = if (secure && response.has("device_credential")) TrustedSession(response.getString("session_id"), token,
            response.getString("device_id"), response.getString("device_credential")) else null
        return LoginResult(token, Identity(response.getString("role"), response.getString("display_name")), trusted)
    }
    override fun restore(saved: TrustedSession): LoginResult {
        check(secure)
        checkPilot()
        try {
            val me = request("/auth/me", token = saved.token)
            if (me.getString("session_id") != saved.sessionId || me.getString("device_id") != saved.deviceId)
                throw ApiFailure(401, "RESUME_DENIED")
            return LoginResult(saved.token, Identity(me.getString("role"), me.getString("display_name")), saved)
        } catch (e: ApiFailure) {
            if (e.status != 401 || e.code != "UNAUTHENTICATED") throw e
        }
        return parseLogin(request("/auth/resume", "POST", body = JSONObject().put("session_id",saved.sessionId)
            .put("access_token",saved.token).put("device_id",saved.deviceId).put("device_credential",saved.credential)))
    }

    private fun parseControl(json: JSONObject): ControlState {
        val controller = json.optJSONObject("controller")?.let { Controller(it.getString("role"), it.getLong("generation"), it.getLong("deadline")) }
        return ControlState(controller, json.getBoolean("in_control"), json.getInt("heartbeat_interval"))
    }
    override fun status(token: String) = parseControl(request("/status", token = token))
    override fun acquire(token: String) = parseControl(request("/control/acquire", "POST", token))
    override fun heartbeat(token: String, generation: Long) = parseControl(request("/control/heartbeat", "POST", token, JSONObject().put("generation", generation)))
    override fun release(token: String, generation: Long) = parseControl(request("/control/release", "POST", token, JSONObject().put("generation", generation)))
    override fun logout(token: String) { request("/auth/logout", "POST", token) }

    override fun social(path: String, token: String?, body: JSONObject?): JSONObject {
        require(path in setOf("", "/start", "/host", "/request", "/redeem", "/music", "/catalog/search", "/guest/logout", "/guest/action"))
        if (!secure) throw ApiFailure(403, "SOCIAL_WIFI_REQUIRED")
        return request("/social" + path, if (path.isEmpty()) "GET" else "POST", token, body)
    }

    override fun action(token: String, generation: Long, name: String, args: JSONObject) {
        // O servidor é a autoridade; não repetimos automaticamente comandos com efeitos.
        val result = if (name.startsWith("pointer.") || name.startsWith("keyboard."))
            input.send(token, generation, name, args)
        else request("/actions", "POST", token, JSONObject().put("generation", generation).put("action", name).put("args", args))
        if (!result.has("executed") || !PilotProtocol.actionMatches(result.optString("status"), result.optString("mode"), name, result.optString("action"), generation, result.optLong("generation", -1), result.getBoolean("executed"), result.optString("dispatch")))
            throw ApiFailure(0, "UNSUPPORTED_SERVER")
    }
}
