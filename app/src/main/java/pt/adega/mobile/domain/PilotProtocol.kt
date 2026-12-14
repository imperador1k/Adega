package pt.adega.mobile.domain

/** Explicit opt-in development client. Never silently accepts simulation or another server. */
object PilotProtocol {
    const val VERSION = "0.6-dev"
    const val MODE = "linux-pilot"
    const val SCOPE = "identity-control-linux-pilot"
    fun healthMatches(status: String, version: String, mode: String, scope: String) =
        status == "ok" && version == VERSION && mode == MODE && scope == SCOPE

    fun actionMatches(status: String, mode: String, expectedAction: String, action: String,
                      expectedGeneration: Long, generation: Long, executed: Boolean, dispatch: String): Boolean {
        if (status != "accepted" || mode != MODE || expectedAction != action || expectedGeneration != generation) return false
        return if (dispatch == "launched") !executed && action in setOf("app.launch", "app.home")
        else dispatch == "dispatched" && executed && action != "app.launch"
    }
}
