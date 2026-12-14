package pt.adega.mobile.ui

import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.unit.dp
import java.io.File
import org.junit.*
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import pt.adega.mobile.BuildConfig
import pt.adega.mobile.ui.theme.*
import pt.adega.mobile.updates.*

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w390dp-h844dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class UpdateCardTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    // UI fixture only. No package is downloaded, published or installed by this test.
    private val release =
        Release(
            BuildConfig.VERSION_CODE,
            BuildConfig.VERSION_NAME,
            0,
            "",
            "O comando mantém-se estável durante a sincronização. Podes agora procurar e instalar atualizações a partir do Perfil.",
        )
    private val offer = mutableStateOf(Offer(release))
    private var later = false

    private fun show() {
        compose.setContent {
            AdegaTheme {
                Box(
                    Modifier.fillMaxSize().background(Deep).padding(24.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    UpdateCard(offer.value, "1.0-rc1", 2, { later = true }) {
                        offer.value = Offer(release, Stage.Download, 54)
                    }
                }
            }
        }
    }

    private fun capture(name: String) {
        val bitmap =
            compose.runOnIdle {
                val view = compose.activity.window.decorView
                Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888).also {
                    view.draw(Canvas(it))
                }
            }
        val folder = File("build/review").apply { mkdirs() }
        File(folder, "$name.png").outputStream().use {
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Test
    fun offerProgressAndConfirmation() {
        show()
        compose.onNodeWithText("Atualizar agora").assertIsEnabled()
        capture("offer")
        compose.onNodeWithText("Atualizar agora").performClick()
        compose.onNodeWithText("54 %").assertExists()
        capture("progress")
        compose.runOnIdle { offer.value = Offer(release, Stage.Ready) }
        compose.onNodeWithText("Instalar no Android").assertIsEnabled()
        capture("ready")
        compose.onNodeWithText("Mais tarde").performClick()
        Assert.assertTrue(later)
    }

    @Test
    @Config(qualifiers = "w320dp-h480dp-xhdpi")
    fun smallScreenCanPostpone() {
        show()
        compose.onNodeWithText("Mais tarde").performScrollTo().performClick()
        Assert.assertTrue(later)
    }
}
