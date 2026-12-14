package pt.adega.mobile.ui

import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import org.json.JSONObject
import pt.adega.mobile.data.AdegaRepository
import pt.adega.mobile.data.ApiFailure
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.domain.SwitchRequest
import pt.adega.mobile.domain.PointerBuffer
import pt.adega.mobile.domain.PointerCommand
import java.util.concurrent.Executors

class AdegaViewModel : ViewModel() {
    private val repository = AdegaRepository()
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private var token: String? = null
    private var foreground = false
    private var closed = false
    private val pointer = PointerBuffer()
    private var pointerGeneration: Long? = null
    private var tickWaiting = false
    private var pumpScheduled = false
    private fun postPump() {
        if (!pumpScheduled) { pumpScheduled = true; main.postDelayed(pump, 100) }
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
            if (state.busy || tickWaiting) { postPump(); return }
            val current = token ?: return
            val generation = pointerGeneration ?: return
            val command = pointer.take() ?: return
            val (name, args) = when (command) {
                is PointerCommand.Move -> "pointer.move" to JSONObject().put("dx", command.dx).put("dy", command.dy)
                PointerCommand.Tap -> "pointer.click" to JSONObject().put("button", "left").put("count", 1)
            }
            runRequest(quiet = true, pointerRequest = true,
                work = { repository.action(current, generation, name, args) },
                success = { state = state.copy(pointerAccepted = state.pointerAccepted + 1) })
            // No replay or catch-up burst after a slow or failed request.
            if (pointer.pending) postPump()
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
    fun pointerTap() {
        if (!preparePointer()) return
        pointer.tap()
        schedulePointer()
    }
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
            if (state.busy) { tickWaiting = true; main.postDelayed(this, 200); return }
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
        refresh(quiet = true)
        main.postDelayed(tick, 10_000)
    }
    fun onBackground() {
        foreground = false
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
                }
            }
        }
    }

    private fun handleFailure(e: Exception) {
        cancelPointer()
        val code = (e as? ApiFailure)?.code
        if (code == "UNAUTHENTICATED") {
            token = null
            state = MobileState(message = "A sessão terminou. Volta a iniciar sessão.", error = true)
            return
        }
        val message = when (code) {
            "INVALID_CREDENTIALS" -> "Credenciais inválidas."
            "RATE_LIMITED" -> "Demasiadas tentativas. Tenta mais tarde."
            "SESSION_CHANGED" -> "A sessão anterior mudou. Inicia o pedido novamente."
            "CONTROL_BUSY" -> "O comando está ocupado pelo Owner."
            "STALE_CONTROL" -> "Perdeste o controlo. Atualiza o estado."
            "UNSUPPORTED_SERVER" -> "É necessário o Core 0.5-dev em modo de simulação."
            null -> "Falha de comunicação. Confirma o servidor e atualiza o estado."
            else -> "Pedido recusado ($code)."
        }
        state = state.copy(control = null, pendingSwitch = null, message = message, error = true)
    }

    fun login(account: String, password: String, confirm: Boolean) {
        if (state.identity != null || state.busy) return
        val pending = state.pendingSwitch
        val expected = if (confirm && pending != null && pending.account == account) pending.activeSessionId else null
        if (confirm && expected == null) return
        runRequest(work = { repository.login(account, password, expected) }, success = { result ->
            token = result.token
            state = MobileState(identity = result.identity, message = "Sessão iniciada.")
            refresh(quiet = true)
        }, failure = { e ->
            if (e is ApiFailure && e.code == "SESSION_ACTIVE" && e.activeSessionId != null) {
                state = state.copy(pendingSwitch = SwitchRequest(account, e.activeSessionId), message = "Existe outra sessão ativa. Confirma a troca e volta a introduzir a palavra-passe.", error = false)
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
        runRequest(work = { repository.release(current, generation) }, success = { state = state.copy(control = it, message = "Comando libertado.") })
    }
    fun action(name: String, args: JSONObject = JSONObject()) {
        val current = token ?: return
        val generation = state.control?.controller?.generation ?: return
        if (!state.canSend) return
        cancelPointer()
        runRequest(work = { repository.action(current, generation, name, args) }, success = { state = state.copy(message = "Comando aceite (simulação).") })
    }
    fun logout() {
        val current = token ?: return
        if (state.busy) return
        cancelPointer()
        runRequest(work = { repository.logout(current) }, success = {
            token = null
            state = MobileState(message = "Sessão terminada.")
        })
    }
    override fun onCleared() {
        closed = true
        cancelPointer()
        foreground = false
        token = null
        main.removeCallbacksAndMessages(null)
        worker.shutdownNow()
        super.onCleared()
    }
}
