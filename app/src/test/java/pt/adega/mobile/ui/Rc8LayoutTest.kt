package pt.adega.mobile.ui

import android.app.Application
import android.graphics.Bitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import pt.adega.mobile.domain.*

import androidx.compose.foundation.layout.Column
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import org.json.JSONObject
import org.junit.Rule
import org.junit.Test
import pt.adega.mobile.ui.theme.AdegaTheme

@org.junit.runner.RunWith(org.robolectric.RobolectricTestRunner::class)
@org.robolectric.annotation.Config(sdk=[35], qualifiers="w412dp-h915dp-xxhdpi")
@org.robolectric.annotation.GraphicsMode(org.robolectric.annotation.GraphicsMode.Mode.NATIVE)
class Rc8LayoutTest {
    @get:Rule val compose = androidx.compose.ui.test.junit4.createAndroidComposeRule<androidx.activity.ComponentActivity>()

    private fun capture(name:String) {
        compose.waitForIdle()
        val bitmap = compose.runOnIdle {
            val view=compose.activity.window.decorView
            Bitmap.createBitmap(view.width,view.height,Bitmap.Config.ARGB_8888).also { view.draw(android.graphics.Canvas(it)) }
        }
        bitmap.compress(Bitmap.CompressFormat.PNG,100,java.io.File(java.io.File("build/review").apply{mkdirs()},"rc9-$name.png").outputStream())
    }

    @Test @org.robolectric.annotation.Config(qualifiers="w740dp-h360dp-land-xhdpi")
    fun reviewWide() { screens("wide") }

    @Test fun updatesPanel() {
        val app=ApplicationProvider.getApplicationContext<Application>()
        val prefs=app.getSharedPreferences("adega_updates",0)
        prefs.edit().putLong("last-stable",System.currentTimeMillis())
            .putString("history","Ensaio · estável · Sistema atualizado")
            .putString("latest-stable","1.0-rc9").commit()
        val updates=pt.adega.mobile.updates.UpdateViewModel(app)
        compose.setContent {
            AdegaTheme {
                androidx.compose.material3.Surface(color=pt.adega.mobile.ui.theme.Deep) {
                    androidx.compose.runtime.CompositionLocalProvider(LocalUpdates provides updates) {
                        androidx.compose.foundation.layout.Column {
                            UpdatePreference(true)
                            AcerUpdates("","test",false)
                        }
                    }
                }
            }
        }
        compose.onNodeWithText("Histórico de atualizações").performClick()
        compose.onNodeWithText("Atualizações da ADEGA").performClick()
        capture("updates")
        prefs.edit().clear().commit()
    }
    @Test fun review() { screens("") }
    private fun screens(prefix:String) {
        val model = AdegaViewModel(ApplicationProvider.getApplicationContext<Application>())
        val profile = MobileState(Identity("OWNER","Miguel"),ControlState(Controller("OWNER",1,100),true,10))
        model.javaClass.getDeclaredMethod("setState",MobileState::class.java).apply{isAccessible=true}.invoke(model,profile)
        compose.setContent { AdegaTheme { androidx.compose.material3.Surface(color = androidx.compose.material3.MaterialTheme.colorScheme.background) { AdegaScreen(model) } } }
        capture(prefix+"home")
        compose.onNodeWithText("Comando").performClick()
        capture(prefix+"remote")
        compose.onNodeWithText("Perfil").performClick()
        capture(prefix+"profile")
        compose.onNodeWithText("Diagnóstico do comando").performScrollTo().performClick()
        compose.onNodeWithText("Copiar diagnóstico sem dados pessoais").performScrollTo()
        capture(prefix+"diagnostics")
        compose.onNodeWithText("Início").performClick()
        compose.onNodeWithText("After Hours · Jogos").performScrollTo().performClick()
        capture(prefix+"after")
    }

    @Test @org.robolectric.annotation.Config(qualifiers="w320dp-h568dp-xhdpi")
    fun compact() {
        val model=AdegaViewModel(ApplicationProvider.getApplicationContext<Application>())
        compose.setContent { AdegaTheme { androidx.compose.material3.Surface(color = androidx.compose.material3.MaterialTheme.colorScheme.background) { AdegaScreen(model) } } }
        compose.onNodeWithText("After Hours · Jogos").performScrollTo().assertIsDisplayed()
        capture("connect")
    }
}
