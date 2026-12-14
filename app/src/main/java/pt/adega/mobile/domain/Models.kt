package pt.adega.mobile.domain

data class Identity(val role: String, val displayName: String)
data class Controller(val role: String, val generation: Long, val deadline: Long)
data class ControlState(val controller: Controller?, val inControl: Boolean, val heartbeatInterval: Int)
data class SwitchRequest(val account: String, val activeSessionId: String)

data class MobileState(
    val identity: Identity? = null,
    val control: ControlState? = null,
    val pendingSwitch: SwitchRequest? = null,
    val busy: Boolean = false,
    val message: String = "",
    val error: Boolean = false,
    val pointerSending: Boolean = false,
    val pointerAccepted: Long = 0,
    val pointerLatencyMs: Long? = null
) {
    val canTrackPointer: Boolean get() = identity != null && control?.inControl == true && control.controller != null
    val canSend: Boolean get() = identity != null && !busy && control?.inControl == true && control.controller != null
    val canAcquire: Boolean get() = identity != null && !busy && control != null && !control.inControl &&
        (control.controller == null || identity.role == "OWNER" && control.controller.role in setOf("ADMIN", "GUEST") || identity.role == "ADMIN" && control.controller.role == "GUEST")
}

data class EntertainmentApp(val id: String, val title: String, val subtitle: String)
val entertainmentApps = listOf(
    EntertainmentApp("spotify", "Spotify", "Música"),
    EntertainmentApp("youtube", "YouTube", "Vídeos"),
    EntertainmentApp("rtp", "Televisão", "RTP Play"),
    EntertainmentApp("steam", "Steam", "Jogos"),
    EntertainmentApp("kodi", "Kodi", "Multimédia"),
    EntertainmentApp("radio", "Rádio", "Emissões"),
    EntertainmentApp("lutris", "Lutris", "Jogos"),
    EntertainmentApp("retroarch", "RetroArch", "Retro")
)
