package pt.adega.mobile.domain

/** Announcements are untrusted hints; a caller must verify TLS and kiosk health. */
object DiscoveryCandidate {
    const val TYPE = "_adega._tcp."
    fun matches(type: String) = type.trim('.').equals(TYPE.trim('.'), ignoreCase = true)

    fun address(type: String, port: Int, protocol: String?, ipv4: String?): String? {
        if (!matches(type) || port != 9443 || protocol != "1") return null
        val ip = ipv4 ?: return null
        if (ip != ip.trim() || ip == "127.0.0.1" || LanAddress.parse(ip) == null) return null
        return ip
    }
}
