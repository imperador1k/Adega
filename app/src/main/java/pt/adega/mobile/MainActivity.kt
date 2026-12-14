package pt.adega.mobile

import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModelProvider
import pt.adega.mobile.ui.AdegaScreen
import pt.adega.mobile.ui.AdegaTheme
import pt.adega.mobile.ui.AdegaViewModel

class MainActivity : ComponentActivity() {
    private lateinit var model: AdegaViewModel
    private var networkAllowed by mutableStateOf(false)
    private var started = false
    private var modelForeground = false
    private val debug get() = (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0
    private val localPermission = "android.permission.ACCESS_LOCAL_NETWORK"
    private val permissionLauncher = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        syncPermission()
    }

    private fun hasNetworkPermission(): Boolean =
        Build.VERSION.SDK_INT < 37 || applicationInfo.targetSdkVersion < 37 ||
            checkSelfPermission(localPermission) == PackageManager.PERMISSION_GRANTED

    private fun syncPermission() {
        networkAllowed = hasNetworkPermission()
        val shouldRun = debug && started && networkAllowed
        if (shouldRun != modelForeground) {
            modelForeground = shouldRun
            if (shouldRun) model.onForeground() else model.onBackground()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        model = ViewModelProvider(this)[AdegaViewModel::class.java]
        networkAllowed = hasNetworkPermission()
        setContent {
            AdegaTheme {
                Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    when {
                        !debug -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            Text("Versão de desenvolvimento indisponível.")
                        }
                        !networkAllowed -> Column(
                            Modifier.fillMaxSize().padding(24.dp),
                            verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text("Acesso à rede local", style = MaterialTheme.typography.headlineSmall)
                            Text("A ADEGA precisa de comunicar com o servidor local. Autoriza o acesso para continuar. Se a autorização tiver sido bloqueada, consulta as permissões da app nas definições do Android.", modifier = Modifier.padding(vertical = 16.dp))
                            Button(onClick = { permissionLauncher.launch(localPermission) }) {
                                Text("Permitir acesso à rede local")
                            }
                        }
                        else -> AdegaScreen(model)
                    }
                }
            }
        }
    }
    override fun onStart() {
        super.onStart()
        started = true
        syncPermission()
    }
    override fun onResume() {
        super.onResume()
        syncPermission()
    }
    override fun onStop() {
        started = false
        syncPermission()
        super.onStop()
    }
}
