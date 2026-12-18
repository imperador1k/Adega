package pt.adega.mobile.ui

import kotlinx.coroutines.CompletableDeferred
import pt.adega.mobile.data.SessionApi
import pt.adega.mobile.domain.ControlState
import pt.adega.mobile.domain.PointerStats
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
import pt.adega.mobile.data.traceConnect
import pt.adega.mobile.domain.ConnectCode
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
    val snapshot = socialSnapshot()
    val syncError = mutableStateOf("")
    val message = mutableStateOf("")
}

class AdegaViewModel internal constructor(
    application: Application,
    private val search: ((String) -> Boolean) -> String? = LanDiscovery(application)::find,
    private val connect: (PilotConnection, String) -> SessionApi,
) : AndroidViewModel(application) {
    constructor(application: Application) : this(application, connect = ::AdegaRepository)
    var stats by mutableStateOf(PointerStats())
        private set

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
    private var repository = connect(PilotConnection.WIFI, lanAddress)
    fun scanCode(text: String) {
        val ip = ConnectCode.parse(text)
        if (ip == null) {
            state = state.copy(message = "Código inválido. Usa o QR de ADEGA Connect na televisão.", error = true)
            return
        }
        traceConnect("qr.accepted")
        discoverServer(ip)
    }
    fun updateLanAddress(value: String) {
        val ip = ConnectCode.parse("ADEGA:1:" + value.trim())
        if (ip == null) {
            state = state.copy(message = "Introduz um endereço IPv4 privado válido.", error = true)
            return
        }
        discoverServer(ip)
    }
    private var initialDiscovery = false
    fun discoverServer() = discoverServer(null)
    private fun discoverServer(explicit: String?) {
        if (!foreground || closed || state.busy || token != null || state.identity != null || state.pendingSwitch != null || !connection.secure) return
        val current = endpointPrefs.getString("address", null)?.let { ConnectCode.parse("ADEGA:1:$it") }
        state = state.copy(message = if (explicit == null) "A procurar a ADEGA na rede local…" else "A verificar a identidade da ADEGA…", error = false)
        runRequest(quiet = true, work = {
            var rejectedCertificate = false
            fun verify(address: String): Boolean {
                val candidate = connect(PilotConnection.WIFI, address)
                traceConnect("https.begin")
                return try { candidate.verifyKiosk(); traceConnect("https.verified"); true }
                catch (_: javax.net.ssl.SSLException) { traceConnect("https.tls-failed"); rejectedCertificate = true; false }
                catch (_: ApiFailure) { traceConnect("https.health-failed"); false }
                catch (_: Exception) { traceConnect("https.unreachable"); false }
                finally { candidate.closeInput() }
            }
            val verified = if (explicit != null) explicit.takeIf(::verify) else {
                val found = try { search(::verify) }
                catch (_: RuntimeException) { traceConnect("nsd.unavailable"); null }
                found ?: current?.takeIf { traceConnect("saved.begin"); verify(it) }
            }
            if (verified == null && rejectedCertificate) throw javax.net.ssl.SSLException("TLS")
            verified
        }, success = { address ->
            if (address == null) {
                initialDiscovery = false
                state = state.copy(message = "Não encontrámos a ADEGA. Confirma o Wi-Fi e a permissão de rede local ou indica o IP do Acer.", error = true)
            } else {
                if (address != lanAddress || current == null) {
                    repository.closeInput()
                    lanAddress = address
                    endpointPrefs.edit().putString("address", address).apply()
                    repository = connect(connection, address)
                }
                initialDiscovery = true
                state = state.copy(message = "ADEGA encontrada. Identidade verificada.", error = false)
                if (foreground && hasSavedSession) restoreSaved()
            }
        }, failure = {
            initialDiscovery = false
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
        repository = connect(value, lanAddress)
        state = MobileState()
    }
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    internal val place=PartyPlace()
    private var token: String? = null
        set(value) {
            if (field!=value) { place.key=null; events.clear(); reconnects=0; lastOk=0L }
            field=value
        }
    internal val events=androidx.compose.runtime.mutableStateListOf<String>()
    internal var reconnects by mutableStateOf(0)
    internal var lastOk by mutableStateOf(0L)
    private var retries=0
    private fun record(code:String){
        if(events.firstOrNull()?.endsWith(code)==true)return
        val time=java.text.SimpleDateFormat("dd/MM HH:mm:ss",java.util.Locale.ROOT).format(java.util.Date())
        events.add(0,"$time · Core · $code")
        if(events.size>32)events.removeAt(32)
    }
    internal fun partyOwner() = token.takeIf { connection.secure && state.identity?.role == "OWNER" }
    internal fun hasPartyAddress() = connection.secure && (state.identity != null || endpointPrefs.getString("address", null) == lanAddress)
    internal var foreground by mutableStateOf(false)
        private set
    // Main-thread scheduler. Only explicit actions change the user-facing busy flag.
    private var inFlight = false
    private var deferredAction: (() -> Unit)? = null
    private var idleWaiter: CompletableDeferred<Unit>? = null
    private var resumePending = false

    internal suspend fun awaitSocialSlot() {
        while (inFlight) {
            val waiter = idleWaiter ?: CompletableDeferred<Unit>().also { idleWaiter = it }
            waiter.await()
        }
    }

    private var closed = false
    private val pointer = RemoteInputQueue()
    private var pointerGeneration: Long? = null
    private var tickWaiting = false
    private var pumpScheduled = false
    private val cadence = PointerCadence(16L)
    private fun postPump() {
        if (!pumpScheduled && !inFlight && !tickWaiting && pointer.pending) {
            pumpScheduled = true
            main.postDelayed(pump, if (pointer.motionFirst) cadence.delayMs(SystemClock.elapsedRealtime()) else 0L)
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
            if (inFlight || tickWaiting) return
            val current = token ?: return
            val generation = pointerGeneration ?: return
            val command = pointer.takeForWire() ?: return
            val (name, args) = when (command) {
                is RemoteInput.Move -> "pointer.move" to JSONObject().put("dx", command.x.toInt()).put("dy", command.y.toInt())
                is RemoteInput.Scroll -> "pointer.scroll" to JSONObject().put("steps", command.steps)
                is RemoteInput.Click -> "pointer.click" to JSONObject().put("button", command.button).put("count", 1)
                is RemoteInput.Text -> "keyboard.text" to JSONObject().put("text", command.text)
                is RemoteInput.Key -> "keyboard.key" to JSONObject().put("key", command.key)
            }
            if (command is RemoteInput.Move || command is RemoteInput.Scroll) cadence.started(SystemClock.elapsedRealtime())
            runRequest(quiet = true, silent = true,
                work = {
                    val start = SystemClock.elapsedRealtime()
                    repository.action(current, generation, name, args)
                    SystemClock.elapsedRealtime() - start
                },
                success = { elapsed -> stats = PointerStats(stats.accepted + 1,
                    stats.latencyMs?.let { (it * 3 + elapsed) / 4 } ?: elapsed) })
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

    // Only read-only status probes may retry. The normal lease timer stays independent.
    private val recovery = Runnable {
        if (foreground && !closed && !inFlight && token != null && state.control == null) refresh(true)
    }
    private var offlineReads = 0

    private val tick = object : Runnable {
        override fun run() {
            if (!foreground || closed) return
            if (inFlight) { tickWaiting = true; return }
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
        if (inFlight) resumePending = true
        else if (token == null && connection.secure && !initialDiscovery && !state.busy) {
            initialDiscovery = true
            discoverServer()
        } else if (token == null && hasSavedSession) restoreSaved() else refresh(quiet = true)
        main.postDelayed(tick, 10_000)
    }
    fun onBackground() {
        foreground = false
        main.removeCallbacks(recovery)
        resumePending = false
        if (deferredAction != null) {
            deferredAction = null
            state = state.copy(busy = false)
        }
        repository.closeInput()
        tickWaiting = false
        cancelPointer()
        main.removeCallbacks(tick)
        state = state.copy(control = null)
        // Nenhuma renovação em segundo plano; o servidor expira o lease.
    }

    private fun <T> runRequest(
        quiet: Boolean = false,
        work: () -> T,
        success: (T) -> Unit,
        failure: ((Exception) -> Unit)? = null,
        silent: Boolean = false,
    ) {
        if (closed || !foreground || state.busy) return
        if (inFlight) {
            if (silent) return
            // One tap during a silent request. Never replay it across a change of authority.
            val session = token
            val visit = guestVisit
            val access = visit?.token?.value
            val control = state.control
            val permissions = visit?.snapshot?.value?.permissions()
            state = state.copy(busy = true)
            deferredAction = {
                if (token == session && guestVisit === visit && visit?.token?.value == access &&
                    permissions == visit?.snapshot?.value?.permissions() && state.control == control) {
                    runRequest(quiet, work, success, failure)
                }
            }
            return
        }
        inFlight = true
        if (!silent) state = state.copy(
            busy = true,
            message = if (quiet) state.message else "",
            error = quiet && state.error,
        )
        worker.execute {
            val result = try { Result.success(work()) } catch (e: Exception) { Result.failure(e) }
            main.post {
                if (closed) return@post
                inFlight = false
                val next = deferredAction
                deferredAction = null
                if (state.busy) state = state.copy(busy = false)
                val previous = token
                result.fold(onSuccess = success, onFailure = { e ->
                    val exception = e as? Exception ?: Exception()
                    if (failure != null) failure(exception) else handleFailure(exception)
                })
                if (previous != token) {
                    stats = PointerStats()
                    retries=0
                    offlineReads = 0
                    main.removeCallbacks(recovery)
                }
                if (!foreground || resumePending) state = state.copy(control = null)
                if (!state.canTrackPointer || state.control?.controller?.generation != pointerGeneration) cancelPointer()
                if (!inFlight && foreground) {
                    if (resumePending) {
                        resumePending = false
                        refresh(quiet = true)
                    } else next?.invoke()
                }
                if (!inFlight && tickWaiting) tick.run()
                if (!inFlight) {
                    postPump()
                    val waiter = idleWaiter
                    idleWaiter = null
                    waiter?.complete(Unit)
                }
            }
        }
    }

    // Only the server enforces the deadline. Renewal alone is not a new presentation state.
    private fun applyControl(next: ControlState) {
        if (retries>0) { reconnects++; record("INFO · Ligação recuperada") }
        retries=0
        lastOk=System.currentTimeMillis()
        offlineReads = 0
        main.removeCallbacks(recovery)
        val old = state.control
        if (old != null && old.inControl == next.inControl &&
            old.controller?.role == next.controller?.role &&
            old.controller?.generation == next.controller?.generation &&
            old.heartbeatInterval == next.heartbeatInterval) return
        state = state.copy(control = next, message = if (state.error) "" else state.message, error = false)
    }

    private fun handleFailure(e: Exception) {
        repository.closeInput()
        cancelPointer()
        val code = (e as? ApiFailure)?.code
        val transient = e !is javax.net.ssl.SSLException &&
            (e is java.io.IOException || e is IllegalStateException || (e is ApiFailure && e.status in 500..599))
        if ((transient || code == "STALE_CONTROL") && foreground && token != null) {
            main.removeCallbacks(recovery)
            val delayMs=longArrayOf(1200,2400,4800)
            if(retries<delayMs.size) main.postDelayed(recovery,delayMs[retries++])
        } else {
            main.removeCallbacks(recovery)
        }
        record(when {
            e is javax.net.ssl.SSLException -> "ERRO · TLS · Confirma a data e o certificado"
            code=="UNAUTHENTICATED" -> "ERRO · AUTH · Volta a entrar"
            code=="STALE_CONTROL" -> "AVISO · LEASE · Consulta o comando"
            e is ApiFailure -> "AVISO · HTTP ${e.status} · Confirma o serviço"
            else -> "AVISO · LAN · Verifica o Wi-Fi e o Acer"
        })
        if (code == "UNAUTHENTICATED") {
            guestVisit = null
            token = null
            state = MobileState(message = "A sessão terminou. A verificar o dispositivo.", error = true)
            if (hasSavedSession && foreground) restoreSaved()
            else state = MobileState(message = "A sessão terminou. Volta a iniciar sessão.", error = true)
            return
        }
        if (code == "FORBIDDEN" && state.identity?.role == "GUEST") {
            guestVisit?.snapshot?.value = null
            guestVisit?.message?.value = "O anfitrião retirou o acesso ao comando."
            token = null
            state = MobileState()
            return
        }
        val message = when (code) {
            "INVALID_CREDENTIALS" -> "Credenciais inválidas."
            "RATE_LIMITED" -> "Demasiadas tentativas. Tenta mais tarde."
            "SESSION_CHANGED" -> "A sessão anterior mudou. Inicia o pedido novamente."
            "CONTROL_BUSY" -> "O comando está ocupado por outro utilizador."
            "STALE_CONTROL" -> "O comando expirou ou passou para outra pessoa."
            "ADAPTER_UNAVAILABLE" -> "O menu do Acer está indisponível. Confirma a sessão na televisão."
            "APPLICATION_UNAVAILABLE" -> "A aplicação não está disponível nesta sessão do Acer."
            "ACTION_FAILED", "HTTP_503" -> "O Acer não confirmou o pedido. Verifica a televisão antes de repetir."
            "FORBIDDEN" -> "O anfitrião retirou a autorização ou não tens permissão. Volta à área Social."
            "UNSUPPORTED_SERVER" -> "O servidor não é compatível. Confirma a versão da ADEGA com o anfitrião."
            null -> if (e is javax.net.ssl.SSLException) "Falha TLS. Confirma o certificado da ADEGA, o endereço e a data do dispositivo." else "Ligação instável. A restabelecer ligação à ADEGA…"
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
        val rediscover = connection.secure && (offlineReads == 1 || offlineReads == 4)
        val address = lanAddress
        runRequest(quiet, work = {
            try {
                address to repository.status(current)
            } catch (failure: java.io.IOException) {
                if (!rediscover || failure is javax.net.ssl.SSLException) throw failure
                // Verify a changed DHCP address without sending credentials to an NSD hint.
                val found = search { ip ->
                    val candidate = connect(PilotConnection.WIFI, ip)
                    try { candidate.verifyKiosk(); true }
                    catch (_: Exception) { false }
                    finally { candidate.closeInput() }
                } ?: throw failure
                val verified = connect(PilotConnection.WIFI, found)
                try { found to verified.status(current) } finally { verified.closeInput() }
            }
        }, success = { (ip, control) ->
            if (ip != lanAddress) {
                repository.closeInput()
                repository = connect(PilotConnection.WIFI, ip)
                lanAddress = ip
                endpointPrefs.edit().putString("address", ip).apply()
            }
            applyControl(control)
        }, failure = {
            offlineReads = if (it is java.io.IOException && it !is javax.net.ssl.SSLException)
                if (offlineReads>=4) 2 else offlineReads+1 else 0
            handleFailure(it)
        }, silent = quiet)
    }
    fun acquire() {
        val current = token ?: return
        if (!state.canAcquire) return
        runRequest(work = { repository.acquire(current) }, success = { state = state.copy(control = it, message = "Comando adquirido.") })
    }
    private fun renew(generation: Long) {
        val current = token ?: return
        runRequest(true, work = { repository.heartbeat(current, generation) }, success = ::applyControl, silent = true)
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
        val title = pt.adega.mobile.domain.entertainmentApps.firstOrNull {
            it.id == args.optString("id")
        }?.title ?: "A aplicação"
        runRequest(work = {
            try {
                repository.action(current, generation, name, args)
                null
            } catch (failure: ApiFailure) {
                if (failure.code !in setOf("APP_ALREADY_OPEN", "APP_OTHER_OPEN", "APP_STARTING",
                        "APP_CLOSING", "APP_BUSY", "APPLICATION_UNAVAILABLE", "LAUNCH_UNCONFIRMED",
                        "ADAPTER_UNAVAILABLE", "ACTION_FAILED", "HTTP_503") ||
                    failure.status !in setOf(409, 503)) throw failure
                // Only a read. Never retry a launch, key, click or other desktop effect.
                failure.code to repository.status(current)
            }
        }, success = { outcome ->
            if (outcome == null) {
                val message = when (name) {
                    "app.launch" -> "Pedido de abertura enviado. Confirma na televisão."
                    "app.home" -> "Pedido de regresso à ADEGA enviado."
                    else -> "Comando enviado ao Acer."
                }
                state = state.copy(message = message)
            } else {
                val (code, confirmed) = outcome
                applyControl(confirmed)
                val same = confirmed.inControl && confirmed.controller?.generation == generation
                val message = if (!same) "O comando mudou ou expirou. Confirma quem tem o controlo."
                else when (code) {
                    "APP_ALREADY_OPEN" -> "$title já está em execução na televisão."
                    "APP_OTHER_OPEN" -> "Há outra aplicação aberta. Volta à ADEGA antes de abrir $title."
                    "APP_STARTING" -> "O Acer ainda está a abrir uma aplicação. Aguarda um momento."
                    "APP_CLOSING" -> "A aplicação anterior ainda está a fechar. Aguarda um momento."
                    "APP_BUSY" -> "Confirma a mensagem no ecrã do Acer antes de continuar."
                    "APPLICATION_UNAVAILABLE" -> "Não foi possível iniciar $title nesta sessão do Acer."
                    "ADAPTER_UNAVAILABLE" -> "O menu do Acer está indisponível. Confirma a sessão na televisão."
                    else -> "O Acer não confirmou o pedido. Verifica a televisão antes de repetir."
                }
                state = state.copy(message = message, error = !same || code != "APP_ALREADY_OPEN")
            }
        })
    }
    fun socialHost(path: String, body: JSONObject? = null, success: (JSONObject) -> Unit, failure: (String) -> Unit, poll: Boolean = false) {
        val current = token ?: return
        if (!connection.secure || !foreground || closed || state.busy || pointer.pending) return
        runRequest(quiet = true, silent = poll, work = { repository.social(path, current, body) }, success = success,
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
        if (generation == null && !inFlight) finish()
        else if (generation == null) runRequest(work = {}, success = { finish() })
        else runRequest(work = { repository.closeInput(); repository.release(current, generation) },
            success = { finish() }, failure = { finish() })
    }
    fun socialGuest(path: String, guestToken: String? = null, body: JSONObject? = null,
                    success: (JSONObject) -> Unit, failure: (String, Boolean) -> Unit, poll: Boolean = false) {
        if (!connection.secure || !foreground || closed || state.busy || token != null || hasSavedSession) return
        runRequest(quiet = true, silent = poll, work = { repository.social(path, guestToken, body) }, success = success,
            failure = { e ->
                if (e is ApiFailure && e.code == "FORBIDDEN") guestVisit?.snapshot?.value = null
                failure(socialMessage(e), e is ApiFailure && e.code == "UNAUTHENTICATED")
            })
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
        deferredAction = null
        idleWaiter?.cancel()
        worker.shutdownNow()
        super.onCleared()
    }
}
