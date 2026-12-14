package pt.adega.mobile.domain

/** Endereço de transporte separado do nome verificado pelo TLS. */
object LanAddress {
    const val DEFAULT = "192.168.1.88"
    fun parse(value: String): ByteArray? {
        val parts = value.trim().split('.')
        if (parts.size != 4 || parts.any { it.isEmpty() || it.length > 3 || it.any { c -> c !in '0'..'9' } || (it.length > 1 && it[0] == '0') }) return null
        val n = parts.map { it.toIntOrNull() ?: return null }
        if (n.any { it !in 0..255 }) return null
        // Acesso privado, incluindo os endpoints locais dos túneis de diagnóstico.
        if (!(n[0] == 10 || n[0] == 172 && n[1] in 16..31 || n[0] == 192 && n[1] == 168 || n == listOf(127,0,0,1))) return null
        return n.map { it.toByte() }.toByteArray()
    }
}
