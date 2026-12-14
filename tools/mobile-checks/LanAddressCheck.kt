import pt.adega.mobile.domain.LanAddress
import pt.adega.mobile.domain.PilotConnection

fun main() {
    val valid = listOf("192.168.1.88", "10.70.29.213", "172.16.0.3", "172.31.255.2", "127.0.0.1", "10.0.2.2")
    val invalid = listOf("8.8.8.8", "0.0.0.0", "127.0.0.2", "172.32.0.1", "192.168.0.256", "10.00.0.1", "10.0.0.1:9443", "adega.home.arpa", "::1", "10.0.0", "10.0.0.-1", "10.0.0.+1")
    valid.forEach { check(LanAddress.parse(it)?.size == 4) { it } }
    invalid.forEach { check(LanAddress.parse(it) == null) { it } }
    check(PilotConnection.WIFI.baseUrl == "https://adega.home.arpa:9443/api/v2")
    check(PilotConnection.WIFI.inputUrl == "wss://adega.home.arpa:9444/api/v2/input")
    check(PilotConnection.USB.baseUrl == "http://127.0.0.1:8766/api/v2")
    check(PilotConnection.EMULATOR.inputUrl == "ws://10.0.2.2:8767/api/v2/input")
    println("22 checks passed")
}
