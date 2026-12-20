package pt.adega.mobile.updates

import android.app.Application
import android.content.Context
import androidx.compose.runtime.*
import androidx.core.content.edit
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import kotlinx.coroutines.*
import pt.adega.mobile.BuildConfig

internal enum class Stage {
    Offer,
    Download,
    Ready,
    Permission,
    CheckingFile,
    Install,
    Retry,
}

internal data class Offer(
    val release: Release,
    val stage: Stage = Stage.Offer,
    val percent: Int = 0,
    val error: String = "",
)

internal class UpdateViewModel(app: Application, private val source: Distribution, private val dev: Boolean = false) :
    AndroidViewModel(app) {
    constructor(app: Application) : this(app, Distribution(app), BuildConfig.DEBUG)

    private val preferences by lazy {
        app.getSharedPreferences("adega_updates", Context.MODE_PRIVATE)
    }
    private var download: Job? = null
    private var file: File? = null
    var checking by mutableStateOf(false)
        private set

    var message by mutableStateOf("")
        private set

    var offer by mutableStateOf<Offer?>(null)
        private set

    private var manualRequest = false

    var beta by mutableStateOf(preferences.getBoolean("beta", false))
        private set
    private val channel get() = if (beta) "beta" else "stable"
    var history by mutableStateOf(preferences.getString("history","").orEmpty())
        private set
    var last by mutableStateOf(preferences.getLong("last-$channel", 0))
        private set
    var latest by mutableStateOf(preferences.getString("latest-$channel","").orEmpty())
        private set
    fun switchChannel() {
        if (checking || offer != null) return
        beta = !beta
        preferences.edit { putBoolean("beta",beta) }
        last=preferences.getLong("last-$channel",0)
        latest=preferences.getString("latest-$channel","").orEmpty()
        checkUpdates()
    }
    private fun record(event:String) {
        val date=java.text.DateFormat.getDateTimeInstance(3,3).format(java.util.Date())
        history=("$date · $channel · $event\n"+history).lines().take(12).joinToString("\n")
        preferences.edit { putString("history",history) }
    }
    fun postpone() {
        preferences.edit { remove("notified-$channel") }
        dismiss()
    }

    init {
        checkUpdates(false)
    }

    fun checkUpdates(manual: Boolean = true) {
        if (dev) { message = "Edição DEV · instala versões de desenvolvimento por USB."; return }
        if (offer != null) return
        if (checking) {
            manualRequest = manualRequest || manual
            return
        }
        checking = true
        manualRequest = manual
        message = ""
        viewModelScope.launch {
            try {
                val selected = channel
                val now = System.currentTimeMillis()
                val due =
                    withContext(Dispatchers.IO) {
                        source.clean()
                        shouldCheck(now, preferences.getLong("last-$selected",0), manual)
                    }
                if (!due && !manualRequest) return@launch
                val release =
                    withContext(Dispatchers.IO) {
                        preferences.edit { putLong("last-$selected", now) }
                        source.check(beta)
                    }
                last=now
                latest=release?.name.orEmpty()
                preferences.edit { putString("latest-$channel",latest) }
                record(if(latest.isEmpty()) "Sem publicação" else "Disponível · $latest")
                val notified = preferences.getInt("notified-$channel", 0)
                if (
                    release != null &&
                        release.shouldOffer(
                            BuildConfig.VERSION_CODE.toLong(),
                            notified,
                            manualRequest,
                        )
                ) {
                    offer = Offer(release)
                    preferences.edit { putInt("notified-$channel", maxOf(notified, release.code)) }
                } else if (manualRequest) {
                    message =
                        if (release == null) "Ainda não há uma versão publicada."
                        else "Tens a versão mais recente."
                }
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                record("Falha na consulta")
                if (manualRequest)
                    message =
                        "Não foi possível verificar as atualizações. Tenta novamente mais tarde."
            } finally {
                checking = false
            }
        }
    }

    fun dismiss() {
        download?.cancel()
        if (offer?.stage == Stage.Download) source.cancel()
        val previous = file
        file = null
        offer = null
        if (previous != null) viewModelScope.launch(Dispatchers.IO) { previous.delete() }
    }

    fun startDownload() {
        val current = offer ?: return
        if (current.stage !in setOf(Stage.Offer, Stage.Retry)) return
        offer = Offer(current.release, Stage.Download)
        download =
            viewModelScope.launch {
                try {
                    file =
                        withContext(Dispatchers.IO) {
                            source.download(current.release) { percent ->
                                ensureActive()
                                launch(Dispatchers.Main) {
                                    if (offer?.stage == Stage.Download)
                                        offer = offer?.copy(percent = percent)
                                }
                            }
                        }
                    record("Validada · "+current.release.name)
                    offer = Offer(current.release, Stage.Ready)
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    ensureActive()
                    retry(current.release, e)
                }
            }
    }

    private fun retry(release: Release, e: Exception) {
        offer =
            Offer(
                release,
                Stage.Retry,
                error =
                    if (e is InvalidPackage)
                        "O ficheiro não passou na validação de integridade, versão ou assinatura. A instalação foi bloqueada."
                    else
                        "A transferência não foi concluída. Confirma a ligação e o espaço disponível.",
            )
    }

    fun prepareInstall(allowed: Boolean) {
        val current = offer ?: return
        if (current.stage !in setOf(Stage.Ready, Stage.Permission)) return
        if (!allowed) {
            offer = current.copy(stage = Stage.Permission, error = "")
            return
        }
        val apk = file ?: return
        offer = current.copy(stage = Stage.CheckingFile, error = "")
        download =
            viewModelScope.launch {
                try {
                    withContext(Dispatchers.IO) { source.recheck(apk, current.release) }
                    offer = current.copy(stage = Stage.Install, error = "")
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    file = null
                    withContext(Dispatchers.IO) { apk.delete() }
                    retry(current.release, e)
                }
            }
    }

    fun handOff(start: (File) -> Unit) {
        if (offer?.stage != Stage.Install) return
        try {
            start(requireNotNull(file))
            // The installer needs the URI after this Activity leaves the foreground.
            file = null
            offer = null
            message = "Confirma a instalação no Android. Se a cancelares, podes voltar a verificar."
        } catch (_: Exception) {
            systemError()
        }
    }

    fun systemError() {
        offer =
            offer?.copy(
                stage = Stage.Ready,
                error =
                    "Não foi possível abrir o instalador. Confirma as permissões nas definições do Android.",
            )
    }

    override fun onCleared() {
        if (checking || offer?.stage == Stage.Download) source.cancel()
    }
}
