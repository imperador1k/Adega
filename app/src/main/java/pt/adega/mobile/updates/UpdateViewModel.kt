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

internal class UpdateViewModel(app: Application, private val source: Distribution) :
    AndroidViewModel(app) {
    constructor(app: Application) : this(app, Distribution(app))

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

    init {
        checkUpdates(false)
    }

    fun checkUpdates(manual: Boolean = true) {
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
                val now = System.currentTimeMillis()
                val due =
                    withContext(Dispatchers.IO) {
                        source.clean()
                        shouldCheck(now, preferences.getLong("last", 0), manual)
                    }
                if (!due && !manualRequest) return@launch
                val release =
                    withContext(Dispatchers.IO) {
                        preferences.edit { putLong("last", now) }
                        source.check()
                    }
                val notified = preferences.getInt("notified", 0)
                if (
                    release != null &&
                        release.shouldOffer(
                            BuildConfig.VERSION_CODE.toLong(),
                            notified,
                            manualRequest,
                        )
                ) {
                    offer = Offer(release)
                    preferences.edit { putInt("notified", maxOf(notified, release.code)) }
                } else if (manualRequest) {
                    message =
                        if (release == null) "Ainda não há uma versão publicada."
                        else "Tens a versão mais recente."
                }
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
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
