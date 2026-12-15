package pt.adega.mobile.domain

/** Version 1 fixes the scheme, verified host and port. The IP is only a DNS hint. */
object ConnectCode {
    private const val PREFIX = "ADEGA:1:"
    fun parse(text: String): String? {
        if (text.length !in 15..23 || !text.startsWith(PREFIX)) return null
        return DiscoveryCandidate.address(DiscoveryCandidate.TYPE, 9443, "1", text.substring(PREFIX.length))
    }
}
