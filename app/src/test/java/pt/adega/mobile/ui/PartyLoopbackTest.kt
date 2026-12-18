package pt.adega.mobile.ui

import org.json.JSONObject
import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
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
import pt.adega.mobile.ui.theme.*

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w390dp-h844dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class PartyLoopbackTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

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


    @Test fun createAndPlay(){
        val python=System.getenv("ADEGA_LOOPBACK_PYTHON")
        Assume.assumeTrue("Teste de integração opcional", !python.isNullOrBlank())
        val process=ProcessBuilder(python,"-B","-m","tools.party_loopback")
            .directory(File("..").canonicalFile)
            .redirectError(ProcessBuilder.Redirect.INHERIT).start()
        try {
            val input=process.inputStream.bufferedReader()
            val output=process.outputStream.bufferedWriter()
            val owner=requireNotNull(input.readLine())
            val calls=java.util.concurrent.ConcurrentLinkedQueue<String>()
            compose.setContent {
                AdegaTheme {
                    Box(Modifier.fillMaxSize().background(Deep).padding(20.dp)) {
                        androidx.compose.material3.Surface(color=Deep) {
                            PartyPanel("",owner,androidx.compose.runtime.remember{PartyPlace()},{true}) { op, body, auth ->
                                calls.add(op)
                                output.write(JSONObject().put("op",op).put("body",body).put("auth",auth).toString())
                                output.newLine()
                                output.flush()
                                JSONObject(input.readLine())
                            }
                        }
                    }
                }
            }
            fun waitText(label:String){
                compose.waitUntil(24000){compose.onAllNodesWithText(label).fetchSemanticsNodes().isNotEmpty()}
            }
            waitText("Configurar")
            capture("rc8-games")
        compose.onNodeWithText("Configurar").performScrollTo().performClick()
        capture("rc8-options")
        compose.onNodeWithText("Rever partida").performScrollTo().performClick()
        waitText("Abrir sala")
            capture("live-create")
            compose.onNodeWithText("Abrir sala").performScrollTo().performClick()
            waitText("Jogar também")
            capture("live-room")
            compose.onNodeWithText("Jogar também").performClick()
            compose.onNodeWithText("Alcunha").performTextInput("Miguel")
            compose.onNodeWithText("Sentar-me à mesa").performScrollTo().performClick()
            waitText("Também estás a jogar.")
            compose.onNodeWithText("Começar").assertExists()
            Assert.assertEquals(1,calls.count{it=="join"})
            compose.onNodeWithText("Começar").performScrollTo().performClick()
            waitText("Pausa")
            capture("rc8-round")
            waitText("Prefiro passar")
            compose.onNodeWithText("Prefiro passar").performScrollTo()
            capture("rc8-player")
            compose.onNodeWithText("Prefiro passar").performClick()
            waitText("Resposta recebida.")
            Assert.assertEquals(1,calls.count{it=="answer"})
            compose.onNodeWithText("Pausa").performScrollTo().performClick()
            waitText("Retomar")
            compose.onNodeWithText("Retomar").performScrollTo().performClick()
            waitText("Pausa")
        }finally{process.destroy()}
    }
}
