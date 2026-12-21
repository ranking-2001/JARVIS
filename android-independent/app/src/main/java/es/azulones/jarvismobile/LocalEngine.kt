package es.azulones.jarvismobile

import android.app.ActivityManager
import android.content.Context
import android.net.Uri
import android.os.StatFs
import android.provider.OpenableColumns
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption

/** Only invoked on the activity's single serial background executor. No network client. */
class LocalEngine(private val context: Context) : AutoCloseable {
    private val model = File(context.filesDir, "assistant.litertlm")
    private val temporary = File(context.filesDir, "assistant-import.litertlm")
    private var engine: Engine? = null
    val hasModel: Boolean get() = model.isFile && AssistantCore.modelSizeOk(model.length())

    val bundled = "Qwen3-0.6B.litertlm"
    val includesQwen by lazy { context.assets.list("")?.contains(bundled) == true }

    fun prepareQwen(progress: (Long) -> Unit) {
        check(!hasModel) { "Ya hay un modelo guardado." }
        val size = context.assets.openFd(bundled).use { it.length }
        install(size, progress) { context.assets.open(bundled) }
    }

    fun memoryOk(): Boolean {
        val info = ActivityManager.MemoryInfo()
        (context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        return !info.lowMemory && info.availMem >= AssistantCore.minFreeRam
    }

    private fun newEngine(path: File): Engine {
        check(memoryOk()) { "No hay suficiente memoria libre para cargar la IA. Cierra otras aplicaciones y vuelve a intentar." }
        val e = Engine(EngineConfig(modelPath = path.absolutePath, backend = Backend.CPU(),
            maxNumTokens = 2048, cacheDir = context.cacheDir.absolutePath))
        try { e.initialize(); return e }
        catch (failure: Throwable) { runCatching { e.close() }; throw failure }
    }

    fun load() {
        check(hasModel) { "Primero selecciona un modelo LiteRT-LM compatible." }
        close()
        engine = newEngine(model)
    }

    fun importModel(uri: Uri, progress: (Long) -> Unit) {
        val resolver = context.contentResolver
        var name = ""
        var known = -1L
        resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE), null, null, null)?.use {
            if (it.moveToFirst()) {
                name = it.getString(0) ?: ""
                if (!it.isNull(1)) known = it.getLong(1)
            }
        }
        require(name.endsWith(".litertlm", ignoreCase = true)) { "Selecciona un archivo .litertlm de una fuente de confianza." }
        install(known, progress) { resolver.openInputStream(uri) ?: error("No se pudo leer el archivo seleccionado.") }
    }

    private fun install(known: Long, progress: (Long) -> Unit, open: () -> java.io.InputStream) {
        temporary.delete()
        val expected = if (known >= 0) known else AssistantCore.maxModelBytes
        check(AssistantCore.diskOk(StatFs(context.filesDir.path).availableBytes, expected)) {
            "Archivo demasiado grande o espacio insuficiente."
        }
        try {
            var n = 0L
            val input = open()
            input.use { stream ->
                temporary.outputStream().use { out ->
                    val buffer = ByteArray(256 * 1024)
                    while (true) {
                        val count = stream.read(buffer)
                        if (count < 0) break
                        n += count
                        check(n <= AssistantCore.maxModelBytes) { "El modelo supera el tamaño permitido." }
                        out.write(buffer, 0, count)
                        if (n % (4 * 1024 * 1024) < count) progress(n)
                    }
                }
            }
            check(AssistantCore.modelSizeOk(n) && (known < 0 || n == known)) { "Modelo vacío, incompleto o demasiado grande." }
            close()
            // Verify that the runtime can initialize the candidate before replacing the previous model.
            newEngine(temporary).use { }
            Files.move(temporary.toPath(), model.toPath(),
                StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
            load()
        } finally { temporary.delete() }
    }

    fun reply(prompt: String): String {
        val e = engine ?: error("Carga el modelo local antes de hacer preguntas abiertas.")
        // Fresh conversation per turn, with explicitly bounded context. No tools or app actions.
        val config = ConversationConfig(systemInstruction = Contents.of(AssistantCore.instruction),
            automaticToolCalling = false)
        val answer = e.createConversation(config).use { it.sendMessage(prompt).toString() }
            .replace(Regex("(?is)<think>.*?(</think>|$)"), "").trim()
        return answer.take(3000).ifBlank { "El modelo no devolvió una respuesta de texto." }
    }

    fun remove() { close(); check(!model.exists() || model.delete()) { "No se pudo borrar el modelo." }; temporary.delete() }
    override fun close() { val e = engine; engine = null; e?.close() }
}
