package pt.adega.mobile.ui

import android.content.Intent
import android.content.pm.PackageManager
import androidx.core.net.toUri
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.core.content.FileProvider
import androidx.lifecycle.withResumed
import java.io.File
import pt.adega.mobile.BuildConfig
import pt.adega.mobile.R
import pt.adega.mobile.ui.theme.*
import pt.adega.mobile.updates.*

internal val LocalUpdates = staticCompositionLocalOf<UpdateViewModel?> { null }

@Composable
internal fun UpdatePreference(owner:Boolean=false) {
    val model = LocalUpdates.current ?: return
    var expanded by remember { mutableStateOf(false) }
    Kicker("Atualizações · "+if(model.beta)"Beta" else "Estável")
    if(model.last>0) Notice("Última consulta · "+java.text.DateFormat.getDateTimeInstance(3,3).format(java.util.Date(model.last)))
    if(model.latest.isNotEmpty()) Notice("Versão no canal · "+model.latest)
    Notice("Compatibilidade · Core API 2 e After Hours 8")
    if(owner) TextButton({model.switchChannel()},enabled=!model.checking && model.offer==null){
        Text(if(model.beta)"Mudar para estável" else "Mudar para beta")
    }
    TextButton({expanded=!expanded}){Text("Histórico de atualizações")}
    if(expanded) Notice(model.history.ifBlank{"Ainda sem verificações."})
    OutlinedButton(
        onClick = { model.checkUpdates() },
        enabled = !model.checking,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Mark(R.drawable.ic_refreshcw, size = 18.dp)
        Spacer(Modifier.width(10.dp))
        Text(if (model.checking) "A verificar…" else "Procurar atualizações")
    }
    Notice(model.message)
}

@Suppress("DEPRECATION")
private fun ComponentActivity.openInstaller(apk: File) {
    val uri = FileProvider.getUriForFile(this, "$packageName.updates", apk)
    val install =
        Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    val handler =
        packageManager
            .queryIntentActivities(
                install,
                PackageManager.MATCH_SYSTEM_ONLY or PackageManager.MATCH_DEFAULT_ONLY,
            )
            .first { it.activityInfo.exported }
            .activityInfo
    startActivity(install.setClassName(handler.packageName, handler.name))
}

@Composable
internal fun UpdateDialog(model: UpdateViewModel, activity: ComponentActivity) {
    val offer = model.offer ?: return
    if (offer.stage == Stage.Install) {
        LaunchedEffect(model, activity) {
            activity.lifecycle.withResumed { model.handOff(activity::openInstaller) }
        }
    }
    Dialog(onDismissRequest = model::dismiss) {
        UpdateCard(offer, BuildConfig.VERSION_NAME, BuildConfig.VERSION_CODE, model::postpone, model::dismiss) {
            when (offer.stage) {
                Stage.Offer,
                Stage.Retry -> model.startDownload()
                Stage.Permission,
                Stage.Ready ->
                    try {
                        val allowed = activity.packageManager.canRequestPackageInstalls()
                        model.prepareInstall(allowed)
                        if (!allowed)
                            activity.startActivity(
                                Intent(
                                    Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    "package:${activity.packageName}".toUri(),
                                )
                            )
                    } catch (_: Exception) {
                        model.systemError()
                    }
                else -> Unit
            }
        }
    }
}

@Composable
internal fun UpdateCard(
    offer: Offer,
    installedName: String,
    installedCode: Int,
    dismiss: () -> Unit,
    ignore: (() -> Unit)? = null,
    accept: () -> Unit,
) {
    val release = offer.release
    val working = offer.stage in setOf(Stage.Download, Stage.CheckingFile, Stage.Install)
    val ready = offer.stage in setOf(Stage.Ready, Stage.Permission)
    Surface(shape = Design.feature, color = Espresso, border = BorderStroke(1.dp, Line)) {
        Column(
            Modifier.widthIn(max = 420.dp)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(22.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Mark(R.drawable.arch, color = Gold, size = 34.dp)
                Spacer(Modifier.width(10.dp))
                Kicker("ADEGA Remote")
            }
            Heading(
                when {
                    ready -> "Pronta a instalar"
                    offer.stage == Stage.Retry -> "Vamos tentar de novo?"
                    offer.stage == Stage.Download -> "A transferir"
                    working -> "A verificar o APK"
                    else -> "Nova atualização"
                }
            )
            Column(
                Modifier.fillMaxWidth().background(Panel, Design.radius).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(9.dp),
            ) {
                VersionRow("Instalada", installedName, installedCode, false)
                HorizontalDivider(color = Line)
                VersionRow("Disponível", release.name, release.code, true)
            }
            when (offer.stage) {
                Stage.Offer -> {
                    Notice("%.1f MiB".format(release.size / 1048576.0))
                    Kicker("Novidades")
                    Text(release.notes, style = AdegaType.bodyMedium, color = Ivory)
                }
                Stage.Download -> {
                    LinearProgressIndicator(
                        progress = { offer.percent / 100f },
                        modifier = Modifier.fillMaxWidth(),
                        color = Gold,
                        trackColor = Raised,
                    )
                    Text(
                        if (offer.percent == 100) "A validar a assinatura…"
                        else "${offer.percent} %",
                        style = AdegaType.titleMedium,
                        color = Gold,
                    )
                }
                Stage.Ready ->
                    Notice(
                        "Integridade e assinatura confirmadas. O Android pode pedir autorização para instalar a partir desta origem."
                    )
                Stage.Permission ->
                    Notice(
                        "Autoriza a instalação nas definições do Android e volta aqui para continuar."
                    )
                Stage.Retry -> Unit
                else -> LinearProgressIndicator(Modifier.fillMaxWidth())
            }
            Notice(offer.error, true)
            if (!working)
                Primary(
                    when (offer.stage) {
                        Stage.Ready -> "Instalar no Android"
                        Stage.Permission -> "Continuar"
                        Stage.Retry -> "Tentar de novo"
                        else -> "Atualizar agora"
                    },
                    true,
                    accept,
                )
            if (offer.stage==Stage.Offer && ignore!=null)
                TextButton(onClick=ignore){Text("Ignorar esta versão")}
            TextButton(onClick = dismiss, modifier = Modifier.fillMaxWidth()) {
                Text(if (working) "Cancelar" else "Mais tarde", color = Soft)
            }
        }
    }
}

@Composable
private fun VersionRow(label: String, name: String, code: Int, new: Boolean) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(label, style = AdegaType.bodySmall, color = Soft, modifier = Modifier.weight(0.43f))
        Text(
            "$name · $code",
            style = AdegaType.labelMedium,
            color = if (new) Gold else Ivory,
            textAlign = TextAlign.End,
            modifier = Modifier.weight(0.57f),
        )
    }
}
