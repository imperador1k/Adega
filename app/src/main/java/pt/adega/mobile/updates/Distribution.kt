package pt.adega.mobile.updates

import android.app.Application
import android.content.pm.ApplicationInfo
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.pm.PackageInfoCompat
import java.io.File
import java.io.IOException
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import okhttp3.Call
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.ResponseBody

/**
 * No LAN DNS, private trust anchors, session headers, redirects or retry of interrupted downloads.
 */
internal class Distribution(
    private val app: Application,
    private val createClient: () -> OkHttpClient = {
        OkHttpClient.Builder()
            .followRedirects(false)
            .followSslRedirects(false)
            .retryOnConnectionFailure(false)
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .build()
    },
) {
    private val http by lazy(createClient)
    @Volatile private var active: Call? = null
    private val folder
        get() = File(app.cacheDir, "updates")

    private fun <T> get(path: String, timeout: Long, read: (ResponseBody) -> T): T {
        val request =
            Request.Builder().url(ORIGIN + path).header("Accept-Encoding", "identity").build()
        val call = http.newCall(request)
        call.timeout().timeout(timeout, TimeUnit.SECONDS)
        active = call
        try {
            return call.execute().use {
                if (it.code != 200) throw IOException()
                read(it.body ?: throw IOException())
            }
        } finally {
            if (active === call) active = null
        }
    }

    fun check(beta: Boolean = false): Release? =
        get(if (beta) "/beta/version.json" else "/version.json", 12) { body ->
            require(body.contentLength() <= MAX_MANIFEST)
            val source = body.source()
            require(!source.request(MAX_MANIFEST + 1))
            readRelease(source.readByteArray())
        }

    fun cancel() {
        active?.cancel()
    }

    fun download(release: Release, progress: (Int) -> Unit): File {
        folder.mkdirs()
        if (folder.usableSpace < release.size * 2 + 16777216L) throw java.io.IOException("Espaço insuficiente")
        val file = File.createTempFile("adega-", ".apk", folder)
        try {
            get(release.path, 300) { body ->
                verify(body.contentLength() == -1L || body.contentLength() == release.size)
                file.outputStream().use { release.copyVerified(body.byteStream(), it, progress) }
            }
            validatePackage(file, release)
            return file
        } catch (e: Exception) {
            file.delete()
            throw e
        }
    }

    fun recheck(file: File, release: Release) {
        file.inputStream().use { release.copyVerified(it, null) }
        validatePackage(file, release)
    }

    fun clean() {
        folder
            .listFiles()
            ?.filter { it.isFile && it.lastModified() < System.currentTimeMillis() - 86400000L }
            ?.forEach { it.delete() }
    }

    @Suppress("DEPRECATION")
    private fun validatePackage(file: File, release: Release) {
        val pm = app.packageManager
        val flags =
            if (Build.VERSION.SDK_INT >= 28) PackageManager.GET_SIGNING_CERTIFICATES
            else PackageManager.GET_SIGNATURES
        fun PackageInfo.identity(): ApkIdentity {
            val signers =
                if (Build.VERSION.SDK_INT >= 28) signingInfo?.apkContentsSigners else signatures
            val certificates =
                signers
                    .orEmpty()
                    .map { MessageDigest.getInstance("SHA-256").digest(it.toByteArray()).hex() }
                    .toSet()
            val info = applicationInfo ?: throw InvalidPackage()
            verify(info.minSdkVersion <= Build.VERSION.SDK_INT)
            return ApkIdentity(
                packageName,
                PackageInfoCompat.getLongVersionCode(this),
                versionName,
                certificates,
                info.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0,
            )
        }
        val archive = pm.getPackageArchiveInfo(file.absolutePath, flags) ?: throw InvalidPackage()
        release.validateIdentity(
            pm.getPackageInfo(app.packageName, flags).identity(),
            archive.identity(),
        )
    }
}
