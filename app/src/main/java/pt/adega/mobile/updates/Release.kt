package pt.adega.mobile.updates

import android.util.JsonReader
import android.util.JsonToken
import java.io.InputStream
import java.io.OutputStream
import java.security.MessageDigest

internal const val PACKAGE = "pt.adega.mobile"
internal const val ORIGIN = "https://adega-site-kappa.vercel.app"
internal const val MAX_MANIFEST = 16384L

internal data class Release(
    val code: Int,
    val name: String,
    val size: Long,
    val digest: String,
    val notes: String,
) {
    val path
        get() = "/downloads/adega-remote-$code.apk"
}

internal fun readRelease(bytes: ByteArray): Release? {
    require(bytes.size <= MAX_MANIFEST)
    val fields = mutableMapOf<String, String>()
    val text = bytes.decodeToString(throwOnInvalidSequence = true)
    JsonReader(text.reader()).use { reader ->
        reader.beginObject()
        while (reader.hasNext()) {
            val key = reader.nextName()
            require(key !in fields)
            fields[key] =
                when (key) {
                    "available" -> {
                        require(reader.peek() == JsonToken.BOOLEAN)
                        reader.nextBoolean().toString()
                    }
                    "sizeBytes",
                    "versionCode" -> {
                        require(reader.peek() == JsonToken.NUMBER)
                        reader.nextString().also { require(it.matches(Regex("[1-9][0-9]{0,9}"))) }
                    }
                    "applicationId",
                    "versionName",
                    "notes",
                    "sha256",
                    "path" -> {
                        require(reader.peek() == JsonToken.STRING)
                        reader.nextString()
                    }
                    else -> throw IllegalArgumentException()
                }
        }
        reader.endObject()
        require(reader.peek() == JsonToken.END_DOCUMENT)
    }
    if (fields == mapOf("available" to "false")) return null
    require(fields["available"] == "true" && fields["applicationId"] == PACKAGE)
    val release =
        Release(
            fields.getValue("versionCode").toInt(),
            fields.getValue("versionName"),
            fields.getValue("sizeBytes").toLong(),
            fields.getValue("sha256"),
            fields.getValue("notes"),
        )
    require(release.code in 3..2100000000 && fields["path"] == release.path)
    require(release.name.matches(Regex("[a-zA-Z0-9._+-]{1,48}")))
    require(release.size in 1..134217728L && release.digest.matches(Regex("[a-f0-9]{64}")))
    require(release.notes.isNotBlank() && release.notes.length <= 2000)
    return release
}

internal fun shouldCheck(now: Long, last: Long, manual: Boolean) =
    manual || last <= 0 || now < last || now - last >= 86400000L

internal fun Release.shouldOffer(installed: Long, notified: Int, manual: Boolean) =
    code > installed && (manual || code > notified)

internal class InvalidPackage : Exception()

internal fun verify(condition: Boolean) {
    if (!condition) throw InvalidPackage()
}

internal data class ApkIdentity(
    val id: String,
    val code: Long,
    val name: String?,
    val certificates: Set<String>,
    val debug: Boolean,
)

internal fun Release.validateIdentity(installed: ApkIdentity, archive: ApkIdentity) {
    verify(installed.id == PACKAGE && archive.id == installed.id && !archive.debug)
    verify(archive.code > installed.code && archive.code == code.toLong() && archive.name == name)
    verify(installed.certificates.isNotEmpty() && installed.certificates == archive.certificates)
}

internal fun ByteArray.hex() = joinToString("") { "%02x".format(it) }

internal fun Release.copyVerified(
    input: InputStream,
    output: OutputStream?,
    progress: (Int) -> Unit = {},
) {
    val hash = MessageDigest.getInstance("SHA-256")
    val buffer = ByteArray(64 * 1024)
    var total = 0L
    var last = 0
    while (true) {
        val n = input.read(buffer)
        if (n < 0) break
        total += n
        verify(total <= size)
        hash.update(buffer, 0, n)
        output?.write(buffer, 0, n)
        val percent = (total * 100 / size).toInt()
        if (percent != last) {
            last = percent
            progress(percent)
        }
    }
    verify(total == size && hash.digest().hex() == digest)
}
