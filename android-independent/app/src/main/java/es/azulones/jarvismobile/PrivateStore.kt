package es.azulones.jarvismobile

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONArray
import org.json.JSONObject
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

data class LocalData(val notes: List<String> = emptyList(), val reminders: List<Reminder> = emptyList())

/** Explicit user data, kept in app-private storage, encrypted with an Android Keystore key. */
object PrivateStore {
    private const val alias = "jarvis_mobile_v1"
    private const val record = "ciphertext"

    private fun key(): SecretKey {
        val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (ks.getKey(alias, null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(alias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build())
            generateKey()
        }
    }

    private fun prefs(context: Context) = context.getSharedPreferences("private_data", Context.MODE_PRIVATE)

    @Synchronized fun read(context: Context): LocalData {
        val encoded = prefs(context).getString(record, null) ?: return LocalData()
        val envelope = JSONObject(encoded)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128,
            Base64.decode(envelope.getString("iv"), Base64.NO_WRAP)))
        val json = JSONObject(String(cipher.doFinal(
            Base64.decode(envelope.getString("body"), Base64.NO_WRAP)), Charsets.UTF_8))
        val notes = json.getJSONArray("notes")
        val reminders = json.getJSONArray("reminders")
        return LocalData((0 until notes.length()).map(notes::getString),
            (0 until reminders.length()).map { i ->
                val r = reminders.getJSONObject(i)
                Reminder(r.getString("id"), r.getString("description"), r.getLong("due"), r.getBoolean("notified"))
            })
    }

    private fun write(context: Context, data: LocalData) {
        val json = JSONObject().put("notes", JSONArray(data.notes))
            .put("reminders", JSONArray(data.reminders.map {
                JSONObject().put("id", it.id).put("description", it.description)
                    .put("due", it.due).put("notified", it.notified)
            }))
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val envelope = JSONObject().put("iv", Base64.encodeToString(cipher.iv, Base64.NO_WRAP))
            .put("body", Base64.encodeToString(cipher.doFinal(json.toString().toByteArray()), Base64.NO_WRAP))
        check(prefs(context).edit().putString(record, envelope.toString()).commit()) { "No se pudo guardar." }
    }

    @Synchronized fun update(context: Context, transform: (LocalData) -> LocalData): LocalData {
        val data = transform(read(context))
        check(data.notes.size <= AssistantCore.maxNotes && data.reminders.size <= AssistantCore.maxReminders)
        write(context, data)
        return data
    }
}
