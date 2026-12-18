package pt.adega.mobile.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Looper
import androidx.activity.ComponentActivity
import androidx.compose.material3.Surface
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.core.app.ApplicationProvider
import java.time.Duration
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.json.JSONObject
import org.junit.*
import org.junit.Assert.*
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import pt.adega.mobile.data.*
import pt.adega.mobile.domain.*
import pt.adega.mobile.ui.theme.AdegaTheme

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w390dp-h844dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class SyncTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()
    private val api = Session()
    private lateinit var model: AdegaViewModel
    private val looper
        get() = shadowOf(Looper.getMainLooper())

    private var renders = 0

    private class Session : SessionApi {
        val beats = AtomicInteger()
        val polls = AtomicInteger()
        val actions = AtomicInteger()
        val releases = AtomicInteger()
        val reads = AtomicInteger()
        @Volatile var actionFailure: Exception? = null
        @Volatile var readFailure: Exception? = null
        @Volatile var blocked = CountDownLatch(0)
        @Volatile var failure: Exception? = null
        @Volatile var lease = ControlState(Controller("OWNER", 1, 100), true, 10)

        override fun closeInput() {}

        override fun verifyKiosk() { failure?.let { throw it } }

        override fun login(account: String, password: String, replaceSessionId: String?) =
            LoginResult("test", Identity("OWNER", "Miguel"))

        override fun restore(saved: TrustedSession): LoginResult = error("unexpected")

        override fun status(token: String): ControlState {
            reads.incrementAndGet()
            readFailure?.let { throw it }
            return lease
        }

        override fun acquire(token: String) = lease

        override fun heartbeat(token: String, generation: Long): ControlState {
            val n = beats.incrementAndGet()
            check(blocked.await(20, TimeUnit.SECONDS))
            failure?.let { throw it }
            return lease.copy(controller = lease.controller?.copy(deadline = 100L + n))
        }

        override fun release(token: String, generation: Long): ControlState {
            releases.incrementAndGet()
            return ControlState(null, false, 10)
        }

        override fun logout(token: String) {}

        override fun social(path: String, token: String?, body: JSONObject?): JSONObject {
            polls.incrementAndGet()
            return JSONObject(
                """{"gathering":{"id":"g","title":"Encontro","party_mode":true},"requests":[],"guests":[],"music":[]}"""
            )
        }

        override fun action(token: String, generation: Long, name: String, args: JSONObject) {
            check(blocked.count == 0L)
            actions.incrementAndGet()
            actionFailure?.let { throw it }
        }
    }

    private fun until(predicate: () -> Boolean) {
        compose.waitUntil(5000) {
            looper.idle()
            predicate()
        }
    }

    private fun start(guest: Boolean = false, keyboard: Boolean = false) {
        model =
            AdegaViewModel(ApplicationProvider.getApplicationContext<Application>(), { null }) { _, _ -> api }
        model.onForeground()
        until { !model.state.busy }
        if (guest)
            model.guestVisit =
                GuestVisit().apply {
                    token.value = "guest"
                    name.value = "Ana"
                }
        else {
            model.login("owner", "test", false, false)
            until { model.state.canSend }
        }
        compose.setContent {
            AdegaTheme {
                Surface {
                    val current = model.state
                    SideEffect { if (current.identity != null) renders++ }
                    if (keyboard) KeyboardContent(current, model) {} else AdegaScreen(model)
                }
            }
        }
        compose.waitForIdle()
    }

    @After
    fun stop() {
        api.blocked.countDown()
        if (::model.isInitialized) model.onBackground()
    }

    private fun capture() =
        compose.runOnIdle {
            val view = compose.activity.window.decorView
            Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888).also {
                view.draw(Canvas(it))
            }
        }

    private fun holdHeartbeat() {
        api.blocked = CountDownLatch(1)
        looper.idleFor(Duration.ofSeconds(10))
        until { api.beats.get() > 0 }
    }

    @Test
    fun delayedHeartbeatDoesNotChangePixelsOrBlockInput() {
        start()
        val before = capture()
        val previous = model.state
        val count = renders
        holdHeartbeat()
        compose.onNodeWithText("Libertar").assertIsEnabled()
        assertTrue(before.sameAs(capture()))
        model.pointerMove(10.0, 12.0)
        assertTrue(model.liveKey("Enter"))
        assertEquals(0, api.actions.get())
        api.blocked.countDown()
        until {
            looper.idleFor(Duration.ofMillis(20))
            model.stats.accepted == 2L
        }
        assertSame(previous, model.state)
        assertEquals(count, renders)
        assertTrue(before.sameAs(capture()))
    }

    @Test
    fun explicitTapDuringHeartbeatRunsExactlyOnce() {
        start()
        holdHeartbeat()
        compose.onNodeWithText("Libertar").performClick()
        assertTrue(model.state.busy)
        assertEquals(0, api.releases.get())
        api.blocked.countDown()
        until { !model.state.busy }
        assertEquals(1, api.releases.get())
    }

    @Test
    fun changedGenerationDiscardsQueuedInputAndAction() {
        start()
        holdHeartbeat()
        model.action("app.home")
        model.pointerTap()
        api.lease = ControlState(Controller("ADMIN", 2, 123), false, 10)
        api.blocked.countDown()
        until { !model.state.canTrackPointer }
        looper.idleFor(Duration.ofMillis(50))
        assertEquals(0, api.actions.get())
        assertFalse(model.state.busy)
    }

    @Test
    fun recoveryReadsBeforeHeartbeatWithoutActions() {
        start()
        api.failure = java.io.IOException()
        looper.idleFor(Duration.ofSeconds(10))
        until { model.state.error }
        api.failure = null
        looper.idleFor(Duration.ofMillis(1300))
        until { model.state.canSend }
        assertEquals(1, model.reconnects)
        assertEquals(0, api.actions.get())
    }

    @Test
    fun disconnectRecoverAndRevoke() {
        start()
        api.failure = java.io.IOException()
        looper.idleFor(Duration.ofSeconds(10))
        until { model.state.error }
        assertFalse(model.state.canSend)
        api.failure = null
        looper.idleFor(Duration.ofSeconds(10))
        until { model.state.canSend }
        assertFalse(model.state.error)
        api.failure = ApiFailure(401, "UNAUTHENTICATED")
        looper.idleFor(Duration.ofSeconds(10))
        until { model.state.identity == null }
        assertFalse(model.state.canSend)
    }

    @Test
    fun keyboardContentAndFocusSurviveRenewals() {
        start(keyboard = true)
        compose.onNodeWithText("Escrever").performTextInput("Olá")
        until { api.actions.get() > 0 }
        looper.idleFor(Duration.ofSeconds(10))
        until { api.beats.get() > 0 }
        compose.onNodeWithText("Olá").assertIsFocused()
        compose.onNodeWithText("Fechar").assertExists()
    }

    @Test
    fun threeMinutesOfSocialPollingWithStableScroll() {
        start()
        compose.onNodeWithText("Social").performClick()
        until { api.polls.get() > 0 }
        compose.onNodeWithText("CONVIDADOS").performScrollTo()
        val bounds = compose.onNodeWithText("CONVIDADOS").fetchSemanticsNode().boundsInRoot
        val initial = model.state
        val count = renders
        repeat(36) {
            val old = api.polls.get()
            looper.idleFor(Duration.ofSeconds(5))
            compose.mainClock.advanceTimeBy(5000, ignoreFrameDuration = true)
            until { api.polls.get() > old }
            compose.onNodeWithText("Social").assertIsSelected()
            assertEquals(
                bounds,
                compose.onNodeWithText("CONVIDADOS").fetchSemanticsNode().boundsInRoot,
            )
            assertSame(initial, model.state)
        }
        assertEquals(count, renders)
        assertTrue(api.beats.get() >= 18)
        assertTrue(api.polls.get() >= 37)
    }

    @Test
    fun guestPollingReusesSnapshotAndStopsInBackground() {
        start(true)
        until { model.guestVisit?.snapshot?.value != null }
        val snapshot = model.guestVisit!!.snapshot.value
        compose.mainClock.advanceTimeBy(4000)
        until { api.polls.get() >= 2 }
        compose.waitForIdle()
        assertSame(snapshot, model.guestVisit!!.snapshot.value)
        assertFalse(model.state.busy)
        model.onBackground()
        val old = api.polls.get()
        compose.mainClock.advanceTimeBy(12000)
        assertEquals(old, api.polls.get())
    }

    @Test
    fun launchFailureRechecksWithoutRetryOrReacquisition() {
        start()
        val before = api.reads.get()
        for ((code, status, message) in listOf(
            Triple("APP_ALREADY_OPEN", 409, "Lutris já"),
            Triple("APP_STARTING", 409, "a abrir"),
            Triple("ACTION_FAILED", 503, "não confirmou"),
        )) {
            api.actionFailure = ApiFailure(status, code)
            model.action("app.launch", JSONObject().put("id", "lutris"))
            until { !model.state.busy }
            assertTrue(model.state.message.contains(message))
            assertTrue(model.state.canSend)
        }
        assertEquals(3, api.actions.get())
        assertEquals(before + 3, api.reads.get())
        assertEquals(0, api.releases.get())
    }

    @Test
    fun revocationDuringRecoveryCancelsQueuedInput() {
        start()
        api.actionFailure = ApiFailure(503, "ACTION_FAILED")
        api.readFailure = ApiFailure(401, "UNAUTHENTICATED")
        model.action("app.launch", JSONObject().put("id", "lutris"))
        model.pointerTap()
        until { model.state.identity == null }
        looper.idleFor(Duration.ofSeconds(2))
        assertEquals(1, api.actions.get())
        assertFalse(model.state.canSend)
    }

    @Test
    fun uncertainInputDeliveryNeverReplaysAndResumeRevalidates() {
        start()
        api.actionFailure = java.io.IOException()
        model.pointerTap()
        model.pointerTap()
        until { model.state.error }
        assertFalse(model.state.canSend)
        api.actionFailure = null
        looper.idleFor(Duration.ofSeconds(2))
        until { model.state.canSend }
        assertEquals(1, api.actions.get())
        model.onBackground()
        assertFalse(model.state.canSend)
        api.lease = ControlState(Controller("ADMIN", 2, 200), false, 10)
        model.onForeground()
        until { model.state.control != null }
        assertFalse(model.state.canSend)
        assertEquals(1, api.actions.get())
    }
    @Test
    fun connectOnlyPersistsVerifiedEndpoints() {
        val app = ApplicationProvider.getApplicationContext<Application>()
        val prefs = app.getSharedPreferences("adega_endpoint", 0)
        prefs.edit().putString("address", "10.1.1.2").commit()
        val searches = AtomicInteger()
        model = AdegaViewModel(app, { verify ->
            searches.incrementAndGet()
            "10.1.1.3".takeIf(verify)
        }) { _, _ -> api }
        model.onForeground()
        until { !model.state.busy }
        assertEquals(1, searches.get())
        assertEquals("10.1.1.3", model.lanAddress)
        api.failure = javax.net.ssl.SSLException("test")
        model.scanCode("ADEGA:1:10.1.1.4")
        until { !model.state.busy }
        assertTrue(model.state.error)
        assertEquals("10.1.1.3", prefs.getString("address", null))
        api.failure = null
        model.scanCode("ADEGA:1:10.1.1.4")
        until { !model.state.busy }
        assertEquals("10.1.1.4", prefs.getString("address", null))
        assertEquals(0, api.actions.get())
        assertNull(model.state.identity)
        compose.setContent { AdegaTheme { Surface { Welcome(model) } } }
        compose.onNodeWithText("Ler QR Code").assertExists()
        compose.waitForIdle()
        java.io.File("build/connect.png").outputStream().use {
            capture().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Test
    fun strictQrGrammar() {
        assertEquals("10.0.0.1", ConnectCode.parse("ADEGA:1:10.0.0.1"))
        for (invalid in listOf("127.0.0.1", "8.8.8.8", "10.00.0.1", "10.0.0.1:9443",
            "10.0.0.1/", "10.0.0.1\n", "10.0.0.1?x", "10.0.0.1@x", " 10.0.0.1"))
            assertNull(ConnectCode.parse("ADEGA:1:$invalid"))
        assertNull(ConnectCode.parse("ADEGA:2:10.0.0.1"))
    }
}
