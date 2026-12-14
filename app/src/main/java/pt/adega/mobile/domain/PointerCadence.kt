package pt.adega.mobile.domain

/** Minimum spacing between request starts; no catch-up bursts after a slow reply. */
class PointerCadence(private val intervalMs: Long = 25L) {
    private var lastStart: Long? = null
    init { require(intervalMs > 0) }
    fun delayMs(now: Long): Long = lastStart?.let { (intervalMs - (now - it).coerceAtLeast(0L)).coerceAtLeast(0L) } ?: 0L
    fun started(now: Long) { lastStart = now }
}

enum class PilotConnection(val host: String, val label: String, val secure: Boolean) {
    WIFI("adega.home.arpa", "Wi-Fi", true),
    EMULATOR("10.0.2.2", "Emulador", false),
    USB("127.0.0.1", "USB", false);
    val baseUrl: String get() = if (secure) "https://$host:9443/api/v2" else "http://$host:8766/api/v2"
    val inputUrl: String get() = if (secure) "wss://$host:9444/api/v2/input" else "ws://$host:8767/api/v2/input"
}
