package pt.adega.mobile.updates

import java.io.*
import java.security.MessageDigest
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import pt.adega.mobile.BuildConfig

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class ReleaseTest {
    private val data = ByteArray(350000) { (it % 251).toByte() }
    private val release =
        Release(
            BuildConfig.VERSION_CODE,
            BuildConfig.VERSION_NAME,
            data.size.toLong(),
            MessageDigest.getInstance("SHA-256").digest(data).hex(),
            "Melhorias na sincronização.",
        )
    private val manifest =
        """{"available":true,"applicationId":"$PACKAGE","versionCode":${release.code},
        "versionName":"${release.name}","path":"${release.path}","sizeBytes":${data.size},
        "sha256":"${release.digest}","notes":"${release.notes}"}"""

    @Test
    fun availableAndUnpublished() {
        assertEquals(release, readRelease(manifest.toByteArray()))
        assertNull(readRelease("""{"available":false}""".toByteArray()))
    }

    @Test
    fun malformedOrRedirectedManifestsAreRejected() {
        val samples =
            listOf(
                "",
                "{}",
                "[]",
                "null",
                manifest + "{}",
                manifest.dropLast(1),
                manifest.replace("true", "false"),
                manifest.replace("true", "1"),
                manifest.replace(PACKAGE, "wrong"),
                manifest.replace(release.path, "https://example.invalid/app.apk"),
                manifest.replace(release.path, "/downloads/../app.apk"),
                manifest.replace(release.digest, "abc"),
                manifest.replace("350000", "134217729"),
                manifest.replace("350000", "-1"),
                manifest.replace("350000", "\"350000\""),
                manifest.replace("350000", "0.1"),
                manifest.replace("350000", "350000,\"sizeBytes\":1"),
                manifest.replace(release.notes, " "),
                manifest.replace(release.notes, "a".repeat(2001)),
                manifest.replace("true", "true,\"url\":\"other\""),
                manifest + " ".repeat(16384),
            )
        samples.forEachIndexed { index, text ->
            assertThrows("sample $index", Exception::class.java) { readRelease(text.toByteArray()) }
        }
    }

    @Test
    fun automaticManualAndPostponed() {
        val installed = release.code - 1L
        assertTrue(release.shouldOffer(installed, 0, false))
        assertFalse(release.shouldOffer(installed, release.code, false))
        assertTrue(release.shouldOffer(installed, release.code, true))
        assertFalse(release.shouldOffer(installed + 1, 0, true))
        assertFalse(release.shouldOffer(installed + 2, 0, true))
        assertFalse(shouldCheck(80000L, 1L, false))
        assertTrue(shouldCheck(80000L, 1L, true))
        assertTrue(shouldCheck(86400001L, 1L, false))
        assertTrue(shouldCheck(1, 2, false))
    }

    @Test
    fun signerPackageVersionAndBuildTypeMustMatch() {
        val apk =
            ApkIdentity(
                PACKAGE,
                release.code.toLong(),
                release.name,
                setOf("test-certificate"),
                false,
            )
        val current = apk.copy(code = apk.code - 1)
        release.validateIdentity(current, apk)
        listOf(
                apk.copy(id = "other"),
                apk.copy(debug = true),
                apk.copy(name = "other"),
                apk.copy(certificates = emptySet()),
                apk.copy(certificates = setOf("other")),
                apk.copy(certificates = apk.certificates + "other"),
                apk.copy(code = current.code),
                apk.copy(code = apk.code + 1),
            )
            .forEach {
                assertThrows(InvalidPackage::class.java) { release.validateIdentity(current, it) }
            }
        assertThrows(InvalidPackage::class.java) { release.validateIdentity(apk, apk) }
        assertThrows(InvalidPackage::class.java) {
            release.validateIdentity(apk.copy(code = apk.code + 1), apk)
        }
    }

    @Test
    fun verifiedBytesAndProgress() {
        val saved = ByteArrayOutputStream()
        val progress = mutableListOf<Int>()
        release.copyVerified(data.inputStream(), saved) { progress.add(it) }
        assertArrayEquals(data, saved.toByteArray())
        assertEquals(100, progress.last())
        assertTrue(progress.zipWithNext().all { it.first < it.second })
    }

    @Test
    fun wrongHashTruncatedOversizedAndInterruptedTransfersFailClosed() {
        listOf(data.copyOf(data.size - 1), data + 1.toByte(), data.clone().also { it[0] = 1 })
            .forEach {
                assertThrows(InvalidPackage::class.java) {
                    release.copyVerified(it.inputStream(), null)
                }
            }
        val interrupted =
            object : ByteArrayInputStream(data) {
                override fun read(b: ByteArray, off: Int, len: Int): Int {
                    if (pos > 0) throw IOException("offline")
                    return super.read(b, off, len)
                }
            }
        assertThrows(IOException::class.java) { release.copyVerified(interrupted, null) }
    }
}
