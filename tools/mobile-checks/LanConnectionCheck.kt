import pt.adega.mobile.domain.PilotConnection
fun main() {
    val wifi = PilotConnection.WIFI
    check(wifi.secure)
    check(wifi.baseUrl == "https://adega.home.arpa:9443/api/v2")
    check(wifi.inputUrl == "wss://adega.home.arpa:9444/api/v2/input")
    check(!PilotConnection.USB.secure)
    check(PilotConnection.USB.baseUrl == "http://127.0.0.1:8766/api/v2")
    check(PilotConnection.USB.inputUrl == "ws://127.0.0.1:8767/api/v2/input")
    check(PilotConnection.EMULATOR.baseUrl == "http://10.0.2.2:8766/api/v2")
    check(PilotConnection.EMULATOR.inputUrl == "ws://10.0.2.2:8767/api/v2/input")
    println("8 LAN connection checks passed")
}
