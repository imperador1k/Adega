package pt.adega.mobile.data

import android.content.Context
import android.os.Build
import java.net.Inet4Address
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import pt.adega.mobile.domain.DiscoveryCandidate
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

private const val CONNECT_TAG = "AdegaConnect"
internal fun traceConnect(stage: String) {
    if (android.util.Log.isLoggable(CONNECT_TAG, android.util.Log.DEBUG))
        android.util.Log.d(CONNECT_TAG, stage)
}

/** Runs on the existing background worker. DNS-SD does not establish trust. */
@Suppress("DEPRECATION")
class LanDiscovery(context: Context) {
    private val nsd = context.getSystemService(Context.NSD_SERVICE) as NsdManager
    private sealed interface Event {
        data class Found(val info: NsdServiceInfo): Event
        object Failed: Event
    }
    fun find(verify: (String) -> Boolean): String? {
        val found = LinkedBlockingQueue<Event>(24)
        val listener = object : NsdManager.DiscoveryListener {
            override fun onDiscoveryStarted(type: String) = traceConnect("nsd.started")
            override fun onDiscoveryStopped(type: String) = Unit
            override fun onStartDiscoveryFailed(type: String, code: Int) { traceConnect("nsd.failed.$code"); found.offer(Event.Failed) }
            override fun onStopDiscoveryFailed(type: String, code: Int) = Unit
            override fun onServiceLost(info: NsdServiceInfo) = Unit
            override fun onServiceFound(info: NsdServiceInfo) {
                traceConnect("nsd.found")
                if (DiscoveryCandidate.matches(info.serviceType)) found.offer(Event.Found(info))
            }
        }
        val attempts = mutableMapOf<String, Int>()
        val addresses = mutableSetOf<String>()
        val deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(7)
        try {
            nsd.discoverServices(DiscoveryCandidate.TYPE, NsdManager.PROTOCOL_DNS_SD, listener)
            while (attempts.values.sum() < 8 && addresses.size < 4) {
                val left = deadline - System.nanoTime()
                if (left <= 0) break
                val event = found.poll(left, TimeUnit.NANOSECONDS)
                if (event == null) { traceConnect("nsd.timeout"); break }
                if (event !is Event.Found) break
                val info = event.info
                val count = attempts.getOrDefault(info.serviceName, 0)
                if (count >= 2) continue
                attempts[info.serviceName] = count + 1
                val result = LinkedBlockingQueue<NsdServiceInfo>(1)
                val failed = NsdServiceInfo()
                nsd.resolveService(info, object : NsdManager.ResolveListener {
                    override fun onResolveFailed(info: NsdServiceInfo, code: Int) { traceConnect("resolve.failed.$code"); result.offer(failed) }
                    override fun onServiceResolved(info: NsdServiceInfo) { result.offer(info) }
                })
                val wait = minOf(deadline - System.nanoTime(), TimeUnit.SECONDS.toNanos(3))
                val resolved = result.poll(wait, TimeUnit.NANOSECONDS)
                if (resolved == null) { traceConnect("resolve.timeout"); break }
                if (resolved === failed) {
                    // Retry only a completed NSD resolution, never an outstanding one.
                    if (count == 0) {
                        Thread.sleep(250)
                        found.offer(event)
                    }
                    continue
                }
                traceConnect("resolve.ok")
                val attrs = resolved.attributes
                fun txt(key: String) = attrs.entries.firstOrNull { it.key.equals(key, true) }
                    ?.value?.toString(Charsets.UTF_8)
                traceConnect("txt.protocol=${txt("protocol") == "1"} ipv4=${txt("ipv4") != null}")
                val hosts = if (Build.VERSION.SDK_INT >= 34) resolved.hostAddresses
                    else listOfNotNull(resolved.host)
                val hints = listOfNotNull(txt("ipv4")) + hosts.filterIsInstance<Inet4Address>().mapNotNull { it.hostAddress }
                for (hint in hints) {
                    if (System.nanoTime() >= deadline || addresses.size >= 4) break
                    val address = DiscoveryCandidate.address(info.serviceType, resolved.port,
                        txt("protocol"), hint) ?: continue
                    if (addresses.add(address) && verify(address)) return address
                }
            }
        } finally {
            traceConnect("nsd.end candidates=${addresses.size}")
            runCatching { nsd.stopServiceDiscovery(listener) }
        }
        return null
    }
}
