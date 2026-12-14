package pt.adega.mobile.data

import org.json.JSONObject
import pt.adega.mobile.domain.ControlState

interface SessionApi {
    fun closeInput()
    fun verifyKiosk()
    fun login(account: String, password: String, replaceSessionId: String?): LoginResult
    fun restore(saved: TrustedSession): LoginResult
    fun status(token: String): ControlState
    fun acquire(token: String): ControlState
    fun heartbeat(token: String, generation: Long): ControlState
    fun release(token: String, generation: Long): ControlState
    fun logout(token: String)
    fun social(path: String, token: String? = null, body: JSONObject? = null): JSONObject
    fun action(token: String, generation: Long, name: String, args: JSONObject)
}
