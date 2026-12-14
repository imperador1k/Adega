package pt.adega.mobile.updates

import android.app.Application
import android.os.Looper
import androidx.test.core.app.ApplicationProvider
import java.io.File
import java.io.IOException
import java.util.concurrent.atomic.AtomicInteger
import okhttp3.*
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import pt.adega.mobile.BuildConfig

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class DistributionTest {
    private val app
        get() = ApplicationProvider.getApplicationContext<Application>()

    private val calls = AtomicInteger()

    private fun server(status: Int = 200, body: String): Distribution {
        return Distribution(app) {
            OkHttpClient.Builder()
                .addInterceptor { chain ->
                    val request = chain.request()
                    check(request.url.isHttps && request.url.toString().startsWith("$ORIGIN/"))
                    check(
                        request.header("Authorization") == null && request.header("Cookie") == null
                    )
                    calls.incrementAndGet()
                    if (status == 0) throw IOException("offline")
                    Response.Builder()
                        .request(request)
                        .protocol(Protocol.HTTP_1_1)
                        .code(status)
                        .message("fixture")
                        .body(body.toResponseBody())
                        .build()
                }
                .build()
        }
    }

    private fun waitForCheck(model: UpdateViewModel) {
        val deadline = System.nanoTime() + 5_000_000_000L
        while (model.checking && System.nanoTime() < deadline) {
            shadowOf(Looper.getMainLooper()).idle()
            Thread.sleep(5)
        }
        assertFalse(model.checking)
    }

    @Test
    fun startupOfflineIsQuietAndManualRetryIsVisible() {
        val model = UpdateViewModel(app, server(0, ""))
        waitForCheck(model)
        assertNull(model.offer)
        assertEquals("", model.message)
        model.checkUpdates()
        waitForCheck(model)
        assertTrue(model.message.isNotBlank())
        assertEquals(2, calls.get())
    }

    @Test
    fun postponeAndReopenManuallyWithoutAutomaticRepeats() {
        val code = BuildConfig.VERSION_CODE + 1
        val source =
            server(
                body =
                    """{"available":true,"applicationId":"$PACKAGE","versionCode":$code,
            "versionName":"test","path":"/downloads/adega-remote-$code.apk","sizeBytes":5,
            "sha256":"${"a".repeat(64)}","notes":"Teste"}"""
            )
        val first = UpdateViewModel(app, source)
        waitForCheck(first)
        assertEquals(Stage.Offer, first.offer?.stage)
        first.dismiss()
        assertNull(first.offer)
        val second = UpdateViewModel(app, source)
        waitForCheck(second)
        assertEquals(1, calls.get())
        assertNull(second.offer)
        second.checkUpdates()
        waitForCheck(second)
        assertEquals(2, calls.get())
        assertEquals(Stage.Offer, second.offer?.stage)
    }

    @Test
    fun redirectOfflineAndOversizedManifest() {
        assertThrows(IOException::class.java) { server(302, "").check() }
        assertThrows(IOException::class.java) { server(0, "").check() }
        assertThrows(IllegalArgumentException::class.java) {
            server(body = " ".repeat(16385)).check()
        }
    }

    @Test
    fun invalidDownloadLeavesNoPartialApk() {
        val release =
            Release(BuildConfig.VERSION_CODE, BuildConfig.VERSION_NAME, 5, "a".repeat(64), "Teste")
        val dir = File(app.cacheDir, "updates")
        listOf("small", "longer", "tiny").forEach { content ->
            assertThrows(InvalidPackage::class.java) { server(body = content).download(release) {} }
            assertTrue(dir.listFiles().orEmpty().isEmpty())
        }
    }
}
