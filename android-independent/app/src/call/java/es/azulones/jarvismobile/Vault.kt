package es.azulones.jarvismobile

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import org.json.JSONArray

internal class Vault(context:Context) {
    private val prefs=context.getSharedPreferences("power",Context.MODE_PRIVATE)
    private fun key():SecretKey {
        val alias="jarvis.power.v1"
        val store=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        return store.getKey(alias,null) as? SecretKey ?: KeyGenerator.getInstance("AES","AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(alias,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            generateKey()
        }
    }
    fun clear(){ prefs.edit().clear().apply() }
    fun save(values:List<String>){
        val cipher=Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE,key())
        val bytes=cipher.iv+cipher.doFinal(JSONArray(values).toString().toByteArray())
        prefs.edit().putString("config",Base64.encodeToString(bytes,Base64.NO_WRAP)).apply()
    }
    fun read():List<String>{
        val encoded=prefs.getString("config",null) ?: return List(5){""}
        val bytes=Base64.decode(encoded,Base64.NO_WRAP)
        val cipher=Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE,key(),GCMParameterSpec(128,bytes.copyOfRange(0,12)))
        val data=JSONArray(String(cipher.doFinal(bytes.copyOfRange(12,bytes.size))))
        return List(5){data.getString(it)}
    }
}
