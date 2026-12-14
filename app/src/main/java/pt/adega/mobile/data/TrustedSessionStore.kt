package pt.adega.mobile.data

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.AtomicFile
import org.json.JSONObject
import java.io.File
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

// Deliberadamente sem data class: não expor segredos num toString automático.
class TrustedSession(val sessionId: String, val token: String, val deviceId: String, val credential: String)

/** Um único dispositivo/conta lembrado localmente; sem backup nem palavra-passe. */
class TrustedSessionStore(context: Context) {
    private val file = AtomicFile(File(context.noBackupFilesDir, "adega-trusted-v1.bin"))
    private val alias = "adega-trusted-v1"
    private fun keyStore() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    private fun key(create: Boolean): SecretKey {
        val existing = keyStore().getKey(alias, null) as? SecretKey
        if (existing != null) return existing
        check(create)
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build())
            generateKey()
        }
    }
    fun save(session: TrustedSession) {
        val data = JSONObject().put("session_id", session.sessionId).put("access_token", session.token)
            .put("device_id", session.deviceId).put("device_credential", session.credential)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key(true))
        check(cipher.iv.size == 12)
        val bytes = cipher.iv + cipher.doFinal(data.toString().toByteArray(Charsets.UTF_8))
        val stream = file.startWrite()
        try { stream.write(bytes); file.finishWrite(stream) }
        catch (e: Exception) { file.failWrite(stream); throw e }
    }
    fun load(): TrustedSession? {
        if (!file.baseFile.exists()) return null
        val bytes = file.readFully()
        check(bytes.size in 29..4096)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(false), GCMParameterSpec(128, bytes.copyOfRange(0,12)))
        val json = JSONObject(String(cipher.doFinal(bytes.copyOfRange(12,bytes.size)), Charsets.UTF_8))
        return TrustedSession(json.getString("session_id"),json.getString("access_token"),json.getString("device_id"),json.getString("device_credential"))
    }
    fun clear() { file.delete(); keyStore().deleteEntry(alias) }
}
