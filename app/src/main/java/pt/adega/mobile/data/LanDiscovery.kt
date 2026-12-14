package pt.adega.mobile.data

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import pt.adega.mobile.domain.DiscoveryCandidate
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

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
            override fun onDiscoveryStarted(type: String) = Unit
            override fun onDiscoveryStopped(type: String) = Unit
            override fun onStartDiscoveryFailed(type: String, code: Int) { found.offer(Event.Failed) }
            override fun onStopDiscoveryFailed(type: String, code: Int) = Unit
            override fun onServiceLost(info: NsdServiceInfo) = Unit
            override fun onServiceFound(info: NsdServiceInfo) {
                if (info.serviceType.trimEnd('.') == DiscoveryCandidate.TYPE.trimEnd('.')) found.offer(Event.Found(info))
            }
        }
        val seen = mutableSetOf<String>()
        val addresses = mutableSetOf<String>()
        val deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(7)
        try {
            nsd.discoverServices(DiscoveryCandidate.TYPE, NsdManager.PROTOCOL_DNS_SD, listener)
            while (seen.size < 4) {
                val left = deadline - System.nanoTime()
                if (left <= 0) break
                val event = found.poll(left, TimeUnit.NANOSECONDS) ?: break
                if (event !is Event.Found) break
                val info = event.info
                if (!seen.add(info.serviceName)) continue
                val result = LinkedBlockingQueue<NsdServiceInfo>(1)
                val failed = NsdServiceInfo()
                nsd.resolveService(info, object : NsdManager.ResolveListener {
                    override fun onResolveFailed(info: NsdServiceInfo, code: Int) { result.offer(failed) }
                    override fun onServiceResolved(info: NsdServiceInfo) { result.offer(info) }
                })
                val resolved = result.poll(3, TimeUnit.SECONDS) ?: break // do not start a second outstanding resolve
                if (resolved === failed) continue
                val attrs = resolved.attributes
                val address = DiscoveryCandidate.address(info.serviceType, resolved.port,
                    attrs["protocol"]?.toString(Charsets.UTF_8), attrs["ipv4"]?.toString(Charsets.UTF_8)) ?: continue
                if (addresses.add(address) && verify(address)) return address
            }
        } finally {
            runCatching { nsd.stopServiceDiscovery(listener) }
        }
        return null
    }
}
