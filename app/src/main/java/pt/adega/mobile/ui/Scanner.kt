package pt.adega.mobile.ui

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.google.zxing.BarcodeFormat
import com.journeyapps.barcodescanner.CameraPreview
import com.journeyapps.barcodescanner.BarcodeView
import com.journeyapps.barcodescanner.DefaultDecoderFactory

@Composable
internal fun ScanButton(enabled: Boolean, onCode: (String) -> Unit) {
    val context = LocalContext.current
    var open by remember { mutableStateOf(false) }
    var denied by remember { mutableStateOf(false) }
    var unavailable by remember { mutableStateOf(false) }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        denied = !it
        open = it
    }
    TextButton(onClick = {
        unavailable = false
        denied = false
        if (context.checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
            open = true
        else permission.launch(Manifest.permission.CAMERA)
    }, enabled = enabled) { Mark(pt.adega.mobile.R.drawable.ic_scan); Spacer(Modifier.width(8.dp)); Text("Ler QR Code") }
    if (unavailable) Notice("A câmara não está disponível. Tenta novamente ou introduz o IP.", true)
    if (denied) Notice("Permite o acesso à câmara nas definições do Android ou introduz o IP.", true)
    if (!open || !enabled) return
    val owner = LocalLifecycleOwner.current
    val scanner = remember(context) {
        BarcodeView(context).apply {
            addStateListener(object : CameraPreview.StateListener {
                override fun previewSized() = Unit
                override fun previewStarted() = Unit
                override fun previewStopped() = Unit
                override fun cameraClosed() = Unit
                override fun cameraError(error: Exception) {
                    unavailable = true
                    open = false
                }
            })
            decoderFactory = DefaultDecoderFactory(listOf(BarcodeFormat.QR_CODE))
        }
    }
    AlertDialog(
        onDismissRequest = { open = false },
        title = { Text("ADEGA Connect") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Text("Na televisão, abre Definições e escolhe ADEGA Connect.")
                AndroidView(factory = { scanner }, modifier = Modifier.fillMaxWidth().aspectRatio(1f))
            }
        },
        confirmButton = { TextButton({ open = false }) { Text("Cancelar") } },
    )
    DisposableEffect(owner, scanner) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_RESUME -> {
                    scanner.decodeSingle { result ->
                        if (open && owner.lifecycle.currentState == Lifecycle.State.RESUMED) {
                            open = false
                            onCode(result.text.orEmpty())
                        }
                    }
                    scanner.resume()
                }
                Lifecycle.Event.ON_PAUSE -> scanner.pause()
                else -> Unit
            }
        }
        owner.lifecycle.addObserver(observer)
        onDispose {
            owner.lifecycle.removeObserver(observer)
            scanner.stopDecoding()
            scanner.pause()
        }
    }
}
