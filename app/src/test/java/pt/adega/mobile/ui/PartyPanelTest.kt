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
class PartyPanelTest {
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
        var room=JSONObject("""{"phase":"idle"}""")
        val owner="test-owner"
        val calls=java.util.concurrent.ConcurrentLinkedQueue<String>()
        compose.setContent {
            AdegaTheme {
                Box(Modifier.fillMaxSize().background(Deep).padding(20.dp)) {
                    androidx.compose.material3.Surface(color=Deep) {
                        PartyPanel("",owner,androidx.compose.runtime.remember{PartyPlace()},{true}) { op, body, auth ->
                            calls.add(op)
                            when(op){
                                "catalog" -> JSONObject("""{"games":{"quiz":"Quiz da Adega"},"avatars":["🦊"],"categories":["Portugal"]}""")
                                "host" -> {
                                    Assert.assertEquals("Bearer $owner",auth)
                                    if(body.optString("command")=="create"){
                                        Assert.assertEquals("quiz",body.getString("game"))
                                        room=JSONObject("""{"phase":"lobby","group":"Amigos","room":"abc","step":0,"title":"Quiz da Adega","players":[],"pin":"013579"}""")
                                    }
                                    room
                                }
                                "join" -> {
                                    Assert.assertNull(auth)
                                    Assert.assertEquals("013579",body.getString("pin"))
                                    room=JSONObject(room.toString()).put("players",org.json.JSONArray("""[{"name":"Miguel","avatar":"🦊"}]"""))
                                    JSONObject().put("token","test-seat").put("state",room)
                                }
                                else -> error(op)
                            }
                        }
                    }
                }
            }
        }
        fun waitText(label:String){
            compose.waitUntil(12000){compose.onAllNodesWithText(label).fetchSemanticsNodes().isNotEmpty()}
        }
        waitText("Configurar")
        compose.onNodeWithText("Configurar").performScrollTo().performClick()
        compose.onNodeWithText("Rever partida").performScrollTo().performClick()
        waitText("Abrir sala")
        capture("party-create")
        compose.onNodeWithText("Abrir sala").performScrollTo().performClick()
        waitText("Jogar também")
        capture("party-room")
        compose.onNodeWithText("Jogar também").performClick()
        compose.onNodeWithText("Alcunha").performTextInput("Miguel")
        compose.onNodeWithText("Sentar-me à mesa").performScrollTo().performClick()
        waitText("Também estás a jogar.")
        compose.onNodeWithText("Começar").assertExists()
        Assert.assertEquals(1,calls.count{it=="join"})
    }
}
