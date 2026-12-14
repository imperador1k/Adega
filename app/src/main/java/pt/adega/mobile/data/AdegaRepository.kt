package pt.adega.mobile.data

import org.json.JSONObject
import pt.adega.mobile.domain.ControlState
import pt.adega.mobile.domain.Controller
import pt.adega.mobile.domain.Identity
import java.net.HttpURLConnection
import java.net.URL

// Credenciais apenas em memória. Este cliente serve exclusivamente o emulador de desenvolvimento.
class ApiFailure(val status: Int, val code: String, val activeSessionId: String? = null) : Exception(code)
class LoginResult(val token: String, val identity: Identity)
class AdegaRepository {
    private val base = "http://10.0.2.2:8766/api/v2"

    private fun request(path: String, method: String = "GET", token: String? = null, body: JSONObject? = null): JSONObject {
        val connection = URL(base + path).openConnection() as HttpURLConnection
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
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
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

    fun checkSimulation() {
        val health = request("/health")
        if (health.optString("status") != "ok" || health.optString("version") != "0.5-dev" || health.optString("mode") != "simulation")
            throw ApiFailure(0, "UNSUPPORTED_SERVER")
    }

    fun login(account: String, password: String, replaceSessionId: String?): LoginResult {
        checkSimulation()
        val body = JSONObject().put("account", account).put("password", password).put("device_label", "Android Emulator")
        replaceSessionId?.let { body.put("replace_session_id", it) }
        val response = request("/auth/login", "POST", body = body)
        return LoginResult(response.getString("access_token"), Identity(response.getString("role"), response.getString("display_name")))
    }

    private fun parseControl(json: JSONObject): ControlState {
        val controller = json.optJSONObject("controller")?.let { Controller(it.getString("role"), it.getLong("generation"), it.getLong("deadline")) }
        return ControlState(controller, json.getBoolean("in_control"), json.getInt("heartbeat_interval"))
    }
    fun status(token: String) = parseControl(request("/status", token = token))
    fun acquire(token: String) = parseControl(request("/control/acquire", "POST", token))
    fun heartbeat(token: String, generation: Long) = parseControl(request("/control/heartbeat", "POST", token, JSONObject().put("generation", generation)))
    fun release(token: String, generation: Long) = parseControl(request("/control/release", "POST", token, JSONObject().put("generation", generation)))
    fun logout(token: String) { request("/auth/logout", "POST", token) }

    fun action(token: String, generation: Long, name: String, args: JSONObject) {
        // O servidor é a autoridade; não repetimos automaticamente comandos com efeitos.
        val result = request("/actions", "POST", token, JSONObject().put("generation", generation).put("action", name).put("args", args))
        if (result.optString("status") != "accepted" || result.optString("mode") != "simulation" || result.optBoolean("executed", true))
            throw ApiFailure(0, "UNSUPPORTED_SERVER")
    }
}
