package pt.adega.mobile.data

import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONObject
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/** Single worker, ordered request/ack; no retries of actions with uncertain delivery. */
internal class InputSocket(private val url: String, dns: okhttp3.Dns = okhttp3.Dns.SYSTEM) {
    private val client = OkHttpClient.Builder().dns(dns).connectTimeout(4, TimeUnit.SECONDS)
        .pingInterval(15, TimeUnit.SECONDS).retryOnConnectionFailure(false)
        .followRedirects(false).followSslRedirects(false).proxy(java.net.Proxy.NO_PROXY).build()
    private sealed interface Event {
        object Open : Event
        data class Message(val text: String) : Event
        data class Failed(val error: Exception) : Event
    }
    private class Link(val token: String) {
        val events = LinkedBlockingQueue<Event>(8)
        @Volatile var dead = false
        lateinit var socket: WebSocket
        var next = 1L
        fun fail(error: Exception) {
            dead = true
            events.clear()
            events.offer(Event.Failed(error))
        }
        fun stop() { fail(IllegalStateException("Input closed")); socket.cancel() }
    }
    private var active: Link? = null
    @Synchronized private fun link(token: String): Pair<Link, Boolean> {
        val previous = active
        if (previous != null && !previous.dead && previous.token == token) return previous to false
        previous?.stop()
        val fresh = Link(token)
        fresh.socket = client.newWebSocket(Request.Builder().url(url)
            .header("Authorization", "Bearer $token").build(), object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                if (!fresh.dead) fresh.events.offer(Event.Open)
            }
            override fun onMessage(webSocket: WebSocket, text: String) {
                if (!fresh.dead && !fresh.events.offer(Event.Message(text))) {
                    fresh.fail(IllegalStateException("Input overflow")); webSocket.cancel()
                }
            }
            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                // Preserve an already received reply, even if the server closes directly after it.
                fresh.dead = true
                fresh.events.offer(Event.Failed(IllegalStateException("Input closed")))
                webSocket.close(1000, null)
            }
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                fresh.dead = true
                fresh.events.offer(Event.Failed(IllegalStateException("Input closed")))
            }
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                fresh.fail(when (response?.code) {
                    401 -> ApiFailure(401, "UNAUTHENTICATED")
                    403 -> ApiFailure(403, "FORBIDDEN")
                    else -> IllegalStateException("Input connection failed")
                })
            }
        })
        active = fresh
        return fresh to true
    }
    private fun await(link: Link): Event = when (val event = link.events.poll(5, TimeUnit.SECONDS)) {
        null -> throw IllegalStateException("Input acknowledgement timeout")
        is Event.Failed -> throw event.error
        else -> event
    }
    @Synchronized fun close() { active?.stop(); active = null }
    fun send(token: String, generation: Long, name: String, args: JSONObject): JSONObject {
        val (link, fresh) = link(token)
        try {
            if (fresh && await(link) != Event.Open) error("Invalid input handshake")
            val id = link.next++
            val payload = JSONObject().put("id", id).put("generation", generation).put("action", name).put("args", args)
            if (link.dead || !link.socket.send(payload.toString())) error("Input unavailable")
            val reply = await(link) as? Event.Message ?: error("Invalid input response")
            val json = JSONObject(reply.text)
            if (json.getLong("id") != id) error("Input response out of order")
            val status = json.getInt("status")
            if (status != 200) throw ApiFailure(status, json.getJSONObject("error").getString("code"))
            return json.getJSONObject("result")
        } catch (e: Exception) {
            synchronized(this) { if (active === link) close() }
            throw e
        }
    }
}
