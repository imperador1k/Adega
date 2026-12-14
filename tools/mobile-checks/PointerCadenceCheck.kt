import pt.adega.mobile.domain.*
fun main() {
    val cadence = PointerCadence()
    check(cadence.delayMs(0) == 0L)
    cadence.started(100)
    check(cadence.delayMs(100) == 25L)
    check(cadence.delayMs(110) == 15L)
    check(cadence.delayMs(124) == 1L)
    check(cadence.delayMs(125) == 0L)
    check(cadence.delayMs(900) == 0L)
    cadence.started(900)
    check(cadence.delayMs(901) == 24L)
    check(cadence.delayMs(899) == 25L)
    check(PilotConnection.EMULATOR.baseUrl == "http://10.0.2.2:8766/api/v2")
    check(PilotConnection.USB.baseUrl == "http://127.0.0.1:8766/api/v2")
    check(pt.adega.mobile.domain.PointerStats().latencyMs == null)
    println("11 cadence and connection checks passed")
}
