package pt.adega.mobile

import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.ViewModelProvider
import pt.adega.mobile.ui.AdegaScreen
import pt.adega.mobile.ui.AdegaViewModel
import pt.adega.mobile.ui.NetworkPermission
import pt.adega.mobile.ui.theme.AdegaTheme

class MainActivity : ComponentActivity() {
    private lateinit var model: AdegaViewModel
    private var networkAllowed by mutableStateOf(false)
    private var started = false
    private var modelForeground = false

    private val localPermission = "android.permission.ACCESS_LOCAL_NETWORK"
    private val permissionLauncher =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { syncPermission() }

    private fun hasNetworkPermission(): Boolean =
        Build.VERSION.SDK_INT < 37 ||
            applicationInfo.targetSdkVersion < 37 ||
            checkSelfPermission(localPermission) == PackageManager.PERMISSION_GRANTED

    private fun syncPermission() {
        networkAllowed = hasNetworkPermission()
        val shouldRun = started && networkAllowed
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
                        !networkAllowed ->
                            NetworkPermission { permissionLauncher.launch(localPermission) }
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
