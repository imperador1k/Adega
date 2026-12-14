package pt.adega.mobile.ui

import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import android.app.Application
import pt.adega.mobile.BuildConfig
import androidx.lifecycle.AndroidViewModel
import pt.adega.mobile.data.TrustedSession
import pt.adega.mobile.data.TrustedSessionStore
import org.json.JSONObject
import pt.adega.mobile.data.AdegaRepository
import pt.adega.mobile.data.ApiFailure
import pt.adega.mobile.data.LanDiscovery
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.domain.SwitchRequest
import pt.adega.mobile.domain.RemoteInputQueue
import pt.adega.mobile.domain.RemoteInput
import pt.adega.mobile.domain.PointerCadence
import pt.adega.mobile.domain.PilotConnection
import pt.adega.mobile.domain.LanAddress
import java.util.concurrent.Executors

// Keep the visit across configuration changes. Never put tokens or handles in saved state.
internal class GuestVisit {
    val name = mutableStateOf("")
    val pending = mutableStateOf<JSONObject?>(null)
    val token = mutableStateOf<String?>(null)
    val snapshot = mutableStateOf<JSONObject?>(null)
    val message = mutableStateOf("")
}

class AdegaViewModel(application: Application) : AndroidViewModel(application) {
    private val store = TrustedSessionStore(application)
    private var saved: TrustedSession? = runCatching { store.load() }.getOrElse {
        runCatching { store.clear() }; null
    }
    var hasSavedSession by mutableStateOf(saved != null)
        private set
    private fun clearSaved() {
        saved = null
        hasSavedSession = false
        runCatching { store.clear() }
    }
    private fun saveTrusted(value: TrustedSession?): Boolean {
        if (value == null) { clearSaved(); return false }
        return try { store.save(value); saved = value; hasSavedSession = true; true }
        catch (_: Exception) { clearSaved(); false }
    }
    fun forgetSaved() {
        if (state.busy || state.identity != null) return
        clearSaved()
        state = MobileState(message = "Credenciais locais esquecidas. Poderás precisar de confirmar a troca de sessão.")
    }
    fun restoreSaved() {
        val record = saved ?: return
        if (!connection.secure || token != null || state.busy) return
        runRequest(work = { repository.restore(record) }, success = { result ->
            token = result.token
            val persisted = saveTrusted(result.trusted)
            state = MobileState(identity = result.identity, message = if (persisted) "Sessão recuperada." else "Sessão recuperada. Não foi possível guardá-la neste dispositivo.")
            refresh(quiet = true)
        }, failure = { e ->
            if (e is ApiFailure && (e.code == "RESUME_DENIED" || e.code == "UNAUTHENTICATED")) {
                clearSaved()
                state = MobileState(message = "Sessão anterior expirada ou substituída. Inicia sessão novamente.", error = true)
            } else handleFailure(e)
        })
    }

    private val endpointPrefs = application.getSharedPreferences("adega_endpoint", android.content.Context.MODE_PRIVATE)
    var sensitivity by mutableStateOf(endpointPrefs.getFloat("sensitivity", 1.75f).coerceIn(.5f, 4f))
        private set
    var haptics by mutableStateOf(endpointPrefs.getBoolean("haptics", true))
        private set
    fun adjustSensitivity(value: Float) { sensitivity = value.coerceIn(.5f, 4f) }
    fun saveSensitivity() { endpointPrefs.edit().putFloat("sensitivity", sensitivity).apply() }
    fun changeHaptics(value: Boolean) {
        haptics = value
        endpointPrefs.edit().putBoolean("haptics", value).apply()
    }
    var lanAddress by mutableStateOf(endpointPrefs.getString("address", LanAddress.DEFAULT) ?: LanAddress.DEFAULT)
        private set
    private var repository = AdegaRepository(PilotConnection.WIFI, lanAddress)
    fun updateLanAddress(value: String) {
        val address = value.trim()
        if (state.busy || state.identity != null || state.pendingSwitch != null || closed || !connection.secure) return
        if (LanAddress.parse(address) == null) {
            state = MobileState(message = "Introduz um endereço IPv4 privado válido.", error = true)
            return
        }
        repository.closeInput()
        lanAddress = address
        endpointPrefs.edit().putString("address", address).apply()
        repository = AdegaRepository(connection, address)
        state = MobileState(message = "Endereço guardado. Liga-te novamente.")
    }
    private val discovery = LanDiscovery(application)
    private var initialDiscovery = false
    fun discoverServer(forceSearch: Boolean = true) {
        if (!foreground || closed || state.busy || token != null || state.identity != null || state.pendingSwitch != null || !connection.secure) return
        val current = lanAddress
        state = state.copy(message = "A procurar a ADEGA na rede local…", error = false)
        runRequest(quiet = true, work = {
            var rejectedCertificate = false
            fun verify(address: String): Boolean {
                val candidate = AdegaRepository(PilotConnection.WIFI, address)
                return try { candidate.verifyKiosk(); true }
                catch (_: javax.net.ssl.SSLException) { rejectedCertificate = true; false }
                catch (_: Exception) { false }
                finally { candidate.closeInput() }
            }
            val verified = if (!forceSearch && verify(current)) current else discovery.find(::verify)
            if (verified == null && rejectedCertificate) throw javax.net.ssl.SSLException("TLS")
            verified
        }, success = { address ->
            if (address == null) {
                state = state.copy(message = "ADEGA não encontrada. Confirma a rede ou indica o endereço manualmente.", error = true)
            } else {
                if (address != lanAddress) {
                    repository.closeInput()
                    lanAddress = address
                    endpointPrefs.edit().putString("address", address).apply()
                    repository = AdegaRepository(connection, address)
                }
                state = state.copy(message = "ADEGA encontrada. Identidade verificada.", error = false)
                if (foreground && hasSavedSession) restoreSaved()
            }
        }, failure = {
            if (it is javax.net.ssl.SSLException) handleFailure(it)
            else state = state.copy(message = "Descoberta indisponível. Podes indicar o endereço manualmente.", error = true)
        })
    }
    var connection by mutableStateOf(PilotConnection.WIFI)
        private set
    val diagnosticsEnabled: Boolean get() = BuildConfig.DEBUG
    fun selectConnection(value: PilotConnection) {
        if (!diagnosticsEnabled && value != PilotConnection.WIFI) return
        if (state.busy || state.identity != null || state.pendingSwitch != null || closed || hasSavedSession) return
        connection = value
        repository.closeInput()
        repository = AdegaRepository(value, lanAddress)
        state = MobileState()
    }
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private var token: String? = null
    private var foreground = false
    private var closed = false
    private val pointer = RemoteInputQueue()
    private var pointerGeneration: Long? = null
    private var tickWaiting = false
    private var pumpScheduled = false
    private val cadence = PointerCadence(16L)
    private fun postPump() {
        if (!pumpScheduled && !state.busy && !tickWaiting && pointer.pending) {
            pumpScheduled = true
            main.postDelayed(pump, cadence.delayMs(SystemClock.elapsedRealtime()))
        }
    }
    private val pump = object : Runnable {
        override fun run() {
            pumpScheduled = false
            if (!foreground || closed || !state.canTrackPointer ||
                state.control?.controller?.generation != pointerGeneration) {
                cancelPointer()
                return
            }
            if (!pointer.pending) return
            if (state.busy || tickWaiting) return
            val current = token ?: return
            val generation = pointerGeneration ?: return
            val command = pointer.take() ?: return
            val (name, args) = when (command) {
                is RemoteInput.Move -> "pointer.move" to JSONObject().put("dx", command.x.toInt()).put("dy", command.y.toInt())
                is RemoteInput.Scroll -> "pointer.scroll" to JSONObject().put("steps", command.steps)
                is RemoteInput.Click -> "pointer.click" to JSONObject().put("button", command.button).put("count", 1)
                is RemoteInput.Text -> "keyboard.text" to JSONObject().put("text", command.text)
                is RemoteInput.Key -> "keyboard.key" to JSONObject().put("key", command.key)
            }
            cadence.started(SystemClock.elapsedRealtime())
            runRequest(quiet = true, pointerRequest = true,
                work = {
                    val start = SystemClock.elapsedRealtime()
                    repository.action(current, generation, name, args)
                    SystemClock.elapsedRealtime() - start
                },
                success = { elapsed -> state = state.copy(pointerAccepted = state.pointerAccepted + 1,
                    pointerLatencyMs = state.pointerLatencyMs?.let { (it * 3 + elapsed) / 4 } ?: elapsed) })
        }
    }

    private fun preparePointer(): Boolean {
        if (!foreground || closed || !state.canTrackPointer) return false
        val generation = state.control?.controller?.generation ?: return false
        if (pointerGeneration != generation) { cancelPointer(); pointerGeneration = generation }
        return true
    }
    private fun schedulePointer() {
        // postDelayed is not reset for every gesture event; continuous motion cannot starve the pump.
        if (pointer.pending) postPump()
    }
    fun pointerMove(dx: Double, dy: Double) {
        if (!preparePointer()) return
        pointer.move(dx, dy)
        schedulePointer()
    }
    fun pointerScroll(steps: Int) {
        if (!preparePointer()) return
        pointer.scroll(steps)
        schedulePointer()
    }
    fun pointerTap(right: Boolean = false) {
        enqueueInput(listOf(RemoteInput.Click(if (right) "right" else "left")))
    }
    private fun enqueueInput(batch: List<RemoteInput>): Boolean {
        if (!preparePointer()) return false
        if (!pointer.enqueue(batch)) {
            state = state.copy(message = "Fila cheia. Aguarda e tenta novamente.", error = true)
            return false
        }
        schedulePointer()
        return true
    }
    fun liveInput(batch: List<RemoteInput>): Boolean = batch.isEmpty() || enqueueInput(batch)
    fun liveKey(key: String) = enqueueInput(listOf(RemoteInput.Key(key)))
    fun cancelPointer() {
        main.removeCallbacks(pump)
        pumpScheduled = false
        pointer.clear()
        pointerGeneration = null
    }
    var state by mutableStateOf(MobileState())
        private set

    private val tick = object : Runnable {
        override fun run() {
            if (!foreground || closed) return
            if (state.busy) { tickWaiting = true; main.postDelayed(this, 25); return }
            tickWaiting = false
            if (token != null) {
                val lease = state.control
                if (lease?.inControl == true && lease.controller != null) renew(lease.controller.generation)
                else refresh(quiet = true)
            }
            main.postDelayed(this, 10_000)
        }
    }

    fun onForeground() {
        foreground = true
        tickWaiting = false
        cancelPointer()
        main.removeCallbacks(tick)
        state = state.copy(control = null)
        if (token == null && connection.secure && !initialDiscovery && !state.busy) {
            initialDiscovery = true
            discoverServer(forceSearch = false)
        } else if (token == null && hasSavedSession) restoreSaved() else refresh(quiet = true)
        main.postDelayed(tick, 10_000)
    }
    fun onBackground() {
        foreground = false
        repository.closeInput()
        tickWaiting = false
        cancelPointer()
        main.removeCallbacks(tick)
        state = state.copy(control = null)
        // Nenhuma renovação em segundo plano; o servidor expira o lease.
    }

    private fun <T> runRequest(quiet: Boolean = false, work: () -> T, success: (T) -> Unit, failure: ((Exception) -> Unit)? = null, pointerRequest: Boolean = false) {
        if (closed || !foreground || state.busy) return
        state = state.copy(busy = true, pointerSending = pointerRequest, message = if (quiet) state.message else "", error = if (quiet) state.error else false)
        worker.execute {
            val result = try { Result.success(work()) } catch (e: Exception) { Result.failure(e) }
            main.post {
                if (!closed) {
                    state = state.copy(busy = false, pointerSending = false)
                    result.fold(onSuccess = success, onFailure = { e ->
                        val exception = e as? Exception ?: Exception()
                        if (failure != null) failure(exception) else handleFailure(exception)
                    })
                    if (!foreground) state = state.copy(control = null)
                    if (!state.canTrackPointer || state.control?.controller?.generation != pointerGeneration) cancelPointer()
                    else if (foreground && pointer.pending) postPump()
                }
            }
        }
    }

    private fun handleFailure(e: Exception) {
        repository.closeInput()
        cancelPointer()
        val code = (e as? ApiFailure)?.code
        if (code == "UNAUTHENTICATED") {
            guestVisit = null
            token = null
            state = MobileState(message = "A sessão terminou. A verificar o dispositivo.", error = true)
            if (hasSavedSession && foreground) restoreSaved()
            else state = MobileState(message = "A sessão terminou. Volta a iniciar sessão.", error = true)
            return
        }
        val message = when (code) {
            "INVALID_CREDENTIALS" -> "Credenciais inválidas."
            "RATE_LIMITED" -> "Demasiadas tentativas. Tenta mais tarde."
            "SESSION_CHANGED" -> "A sessão anterior mudou. Inicia o pedido novamente."
            "CONTROL_BUSY" -> "O comando está ocupado por outro utilizador."
            "STALE_CONTROL" -> "Perdeste o controlo. Atualiza o estado."
            "FORBIDDEN" -> "O anfitrião retirou a autorização ou não tens permissão. Volta à área Social."
            "UNSUPPORTED_SERVER" -> "O servidor não é compatível. Confirma a versão da ADEGA com o anfitrião."
            null -> if (e is javax.net.ssl.SSLException) "Falha TLS. Confirma o certificado da ADEGA, o endereço e a data do dispositivo." else "Falha de comunicação. Confirma o servidor e atualiza o estado."
            else -> "O servidor recusou o pedido. Atualiza o estado antes de repetir."
        }
        state = state.copy(control = null, pendingSwitch = null, message = message, error = true)
    }

    fun login(account: String, password: String, confirm: Boolean, rememberDevice: Boolean = true) {
        if (state.identity != null || state.busy || hasSavedSession) return
        val pending = state.pendingSwitch
        val expected = if (confirm && pending != null && pending.account == account) pending.activeSessionId else null
        if (confirm && expected == null) return
        runRequest(work = { repository.login(account, password, expected) }, success = { result ->
            token = result.token
            val persisted = if (rememberDevice && connection.secure) saveTrusted(result.trusted) else { clearSaved(); false }
            state = MobileState(identity = result.identity, message = if (rememberDevice && connection.secure && !persisted) "Sessão iniciada, mas não foi possível guardá-la." else "Sessão iniciada.")
            refresh(quiet = true)
        }, failure = { e ->
            if (e is ApiFailure && e.code == "SESSION_ACTIVE" && e.activeSessionId != null) {
                state = state.copy(pendingSwitch = SwitchRequest(account, e.activeSessionId), message = "Esta conta já tem uma sessão ativa. Podes substituir a sessão anterior em segurança.", error = false)
            } else handleFailure(e)
        })
    }
    fun cancelSwitch() { if (!state.busy) state = state.copy(pendingSwitch = null, message = "", error = false) }
    fun refresh(quiet: Boolean = false) {
        val current = token ?: return
        runRequest(quiet, work = { repository.status(current) }, success = { state = state.copy(control = it) })
    }
    fun acquire() {
        val current = token ?: return
        if (!state.canAcquire) return
        runRequest(work = { repository.acquire(current) }, success = { state = state.copy(control = it, message = "Comando adquirido.") })
    }
    private fun renew(generation: Long) {
        val current = token ?: return
        runRequest(true, work = { repository.heartbeat(current, generation) }, success = { state = state.copy(control = it) })
    }
    fun release() {
        val current = token ?: return
        val generation = state.control?.controller?.generation ?: return
        if (!state.canSend) return
        cancelPointer()
        runRequest(work = { repository.closeInput(); repository.release(current, generation) }, success = { state = state.copy(control = it, message = "Comando libertado.") })
    }
    fun action(name: String, args: JSONObject = JSONObject()) {
        val current = token ?: return
        val generation = state.control?.controller?.generation ?: return
        if (!state.canSend) return
        if (pointer.pending) { state = state.copy(message = "A terminar os comandos anteriores. Tenta novamente.", error = true); return }
        cancelPointer()
        runRequest(work = { repository.action(current, generation, name, args) }, success = { state = state.copy(message = if (name == "app.launch" || name == "app.home") "Pedido de abertura enviado. Confirma no Acer." else "Comando enviado ao Acer.") })
    }
    fun socialHost(path: String, body: JSONObject? = null, success: (JSONObject) -> Unit, failure: (String) -> Unit) {
        val current = token ?: return
        if (!connection.secure || !foreground || closed || state.busy || pointer.pending) return
        runRequest(quiet = true, work = { repository.social(path, current, body) }, success = success,
            failure = { e -> if (e is ApiFailure && e.code == "UNAUTHENTICATED") handleFailure(e)
                else failure(socialMessage(e)) })
    }
    internal var guestVisit by mutableStateOf<GuestVisit?>(null)
    fun enterGuestRemote(guestToken: String, displayName: String) {
        if (!connection.secure || !foreground || closed || state.busy || token != null || hasSavedSession) return
        runRequest(work = { repository.status(guestToken) }, success = { control ->
            if (!foreground) return@runRequest
            token = guestToken
            state = MobileState(identity = pt.adega.mobile.domain.Identity("GUEST", displayName), control = control)
        })
    }
    fun leaveGuestRemote() {
        if (state.identity?.role != "GUEST" || state.busy) return
        val current = token ?: return
        val generation = state.control?.takeIf { it.inControl }?.controller?.generation
        cancelPointer()
        fun finish() {
            repository.closeInput()
            token = null
            state = MobileState()
        }
        if (generation == null) finish()
        else runRequest(work = { repository.closeInput(); repository.release(current, generation) },
            success = { finish() }, failure = { finish() })
    }
    fun socialGuest(path: String, guestToken: String? = null, body: JSONObject? = null,
                    success: (JSONObject) -> Unit, failure: (String, Boolean) -> Unit) {
        if (!connection.secure || !foreground || closed || state.busy || token != null || hasSavedSession) return
        runRequest(quiet = true, work = { repository.social(path, guestToken, body) }, success = success,
            failure = { e -> failure(socialMessage(e), e is ApiFailure && e.code == "UNAUTHENTICATED") })
    }
    private fun socialMessage(e: Exception): String = when ((e as? ApiFailure)?.code) {
        "NO_GATHERING" -> "Não existe nenhum convívio ativo. Pede ao anfitrião para iniciar um."
        "GATHERING_ACTIVE", "GATHERING_CHANGED" -> "O convívio mudou. Atualiza a lista."
        "REQUEST_CHANGED", "GUEST_CHANGED", "MUSIC_CHANGED" -> "O registo mudou. Atualiza a lista."
        "CONTROL_BUSY" -> "O anfitrião tem o comando. Aguarda que o liberte."
        "FORBIDDEN" -> "Não tens autorização para esta operação."
        "PARTY_DISABLED" -> "O modo de festa está desativado."
        "CATALOG_UNAVAILABLE" -> "O catálogo está indisponível. Podes sugerir manualmente."
        "MUSIC_DUPLICATE" -> "Esta música já está na lista."
        "RATE_LIMITED", "REQUEST_LIMIT", "MUSIC_LIMIT" -> "Limite atingido. Tenta mais tarde."
        "INVALID_SOCIAL_TEXT" -> "Verifica o texto introduzido."
        "UNAUTHENTICATED" -> "O acesso terminou ou foi revogado."
        "HTTP_404" -> "Atualiza o servidor para a versão Social."
        null -> if (e is javax.net.ssl.SSLException) "Não foi possível confirmar a identidade da ADEGA. Verifica a rede e o certificado." else "Falha de comunicação. Atualiza antes de repetir a operação."
        else -> "Não foi possível concluir o pedido. Atualiza o convívio."
    }
    fun logout() {
        val current = token ?: return
        if (state.busy) return
        cancelPointer()
        runRequest(work = { repository.closeInput(); repository.logout(current) }, success = {
            token = null
            clearSaved()
            state = MobileState(message = "Sessão terminada.")
        }, failure = {
            // Um logout deliberado nunca deve acionar uma recuperação automática.
            token = null
            clearSaved()
            state = MobileState(message = "Sessão local terminada. Não foi possível confirmar a revogação no servidor.", error = true)
        })
    }
    override fun onCleared() {
        repository.closeInput()
        guestVisit = null
        closed = true
        cancelPointer()
        foreground = false
        token = null
        main.removeCallbacksAndMessages(null)
        worker.shutdownNow()
        super.onCleared()
    }
}
