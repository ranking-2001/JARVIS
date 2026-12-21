package es.azulones.jarvismobile

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.text.InputFilter
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.widget.*
import java.time.LocalDateTime
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import java.util.UUID
import java.util.concurrent.Executors

interface PhonePanel {
    fun menu()
    fun command(raw:String):Boolean
    fun close()
}

class MainActivity : Activity() {
    private var phone:PhonePanel?=null
    private var phoneButton:Button?=null
    private var inCall=false
    fun callLabel(label:String?){
        inCall=label!=null
        phoneButton?.text=label ?: "Llamar a JARVIS  ·  Mi Acer"
        if(!inCall){ nextTurn=null;stopRecognition();tts?.stop() }
    }
    private var nextTurn:String?=null
    fun callGreeting(){
        if(tab!="Chat") changeTab("Chat")
        val welcome="Señor, ¿qué necesita?"
        if(localVoice) callReport(welcome)
        else { append("JARVIS",welcome); startRecognition() }
    }
    private fun speakLine(message:String){
        val id=UUID.randomUUID().toString()
        nextTurn=if(inCall) id else null
        tts?.speak(message.take(3000),TextToSpeech.QUEUE_FLUSH,null,id)
    }
    fun callReport(message:String){
        if(isDestroyed || isFinishing) return
        append("JARVIS",message)
        if(inCall && !leftScreen && localVoice && recognition==null)
            speakLine(message)
    }
    private val bg = Color.rgb(7,18,30)
    private val panel = Color.rgb(15,35,51)
    private val cyan = Color.rgb(101,228,246)
    private val ink = Color.rgb(234,245,251)
    private val subtle = Color.rgb(151,184,199)
    private val executor = Executors.newSingleThreadExecutor()
    private lateinit var local: LocalEngine
    private lateinit var root: LinearLayout
    private lateinit var body: LinearLayout
    private lateinit var status: TextView
    private lateinit var reactor: ReactorView
    private lateinit var modelButton: Button
    private var chatBox: LinearLayout? = null
    private var chatScroll: ScrollView? = null
    private var input: EditText? = null
    private var send: Button? = null
    private var mic: Button? = null
    private var draft = ""
    private var tab = "Chat"
    private var modelReady = false
    private var busy = false
    private var speakingEnabled = false
    private var notesEnabled = false
    private var tts: TextToSpeech? = null
    private var localVoice = false
    private var recognition: SpeechRecognizer? = null
    private val turns = mutableListOf<Turn>()
    private val messages = mutableListOf<Pair<String, String>>()
    private val pickModel = 100
    private var wakeButton:Button?=null
    private var resumeMic = false
    private val requestMic = 101
    private val requestNotify = 102
    private var leftScreen = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        local = LocalEngine(applicationContext)
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(bg)
            setPadding(dp(16), dp(12), dp(16), dp(10))
            setOnApplyWindowInsetsListener { v, w ->
                val i = w.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.ime())
                v.setPadding(dp(16)+i.left,dp(12)+i.top,dp(16)+i.right,dp(10)+i.bottom)
                w
            }
        }
        setContentView(root)
        val header = horizontal()
        val name = text("JARVIS",26,ink,true)
        header.addView(name, LinearLayout.LayoutParams(0,-2,1f))
        modelButton = button("Modelo", false) { modelMenu() }
        header.addView(button("Estado", false) { showDeviceStatus() })
        header.addView(modelButton)
        root.addView(header)
        status = text("Móvil · sin conexión al PC",13,subtle)
        root.addView(status)
        reactor = ReactorView(this)
        root.addView(reactor, LinearLayout.LayoutParams(-1, dp(135)))
        val tabs = horizontal()
        for (label in listOf("Chat","Memoria","Agenda")) {
            tabs.addView(button(label,false) { changeTab(label) }, LinearLayout.LayoutParams(0,dp(48),1f))
        }
        root.addView(tabs)
        phone=createPanel(this)
        phone?.let { panel ->
            phoneButton=button("Llamar a JARVIS  ·  Mi Acer",false){ stopRecognition();panel.menu() }
            root.addView(phoneButton)
        }
        body = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        root.addView(body,LinearLayout.LayoutParams(-1,0,1f))
        messages.add("JARVIS" to "A su servicio, señor. Pulsa Mic y di «Hey Jarvis, qué hora es» para enviar la pregunta directamente. También puedes escribir «Anota repasar Historia» o «Recuérdame en 30 minutos estudiar». Para preguntas abiertas, pulsa Modelo.")
        changeTab("Chat")
        // The engine is selected explicitly; no automatic loading or microphone.
        tts = TextToSpeech(this) { result ->
            if (result == TextToSpeech.SUCCESS && !isDestroyed) {
                val voice = tts?.voices?.filter { it.locale.language == "es" && !it.isNetworkConnectionRequired }
                    ?.maxByOrNull { it.quality }
                localVoice = voice != null && tts?.setVoice(voice) == TextToSpeech.SUCCESS
            }
        }
        if(phone!=null) tts?.setOnUtteranceProgressListener(object:android.speech.tts.UtteranceProgressListener(){
            override fun onStart(id:String?) {}
            override fun onError(id:String?) {}
            override fun onDone(id:String?){
                root.postDelayed({
                    if(id!=null && id==nextTurn && inCall && !leftScreen && !isDestroyed &&
                        recognition==null && input?.text.isNullOrBlank() && hasWindowFocus()){
                        nextTurn=null
                        startRecognition()
                    }
                },350)
            }
        })
        refreshState()
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density + .5f).toInt()
    private fun shape(color: Int, radius: Float = 12f, border: Int = 0): GradientDrawable =
        GradientDrawable().apply {
            setColor(color); cornerRadius = dp(radius.toInt()).toFloat()
            if (border != 0) setStroke(dp(1), border)
        }
    private fun text(content:String, size:Int=15, color:Int=ink, bold:Boolean=false)=TextView(this).apply {
        this.text = content; textSize=size.toFloat(); setTextColor(color)
        if(bold) setTypeface(typeface,Typeface.BOLD)
        setPadding(dp(6),dp(6),dp(6),dp(6))
    }
    private fun horizontal() = LinearLayout(this).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL }
    private fun button(label:String, primary:Boolean=true, click:()->Unit) = Button(this).apply {
        text=label; isAllCaps=false; setTextColor(if(primary) bg else cyan); textSize=13f
        background=shape(if(primary) cyan else panel,10f,if(primary) 0 else Color.rgb(33,82,105))
        minWidth=0; minimumWidth=0; minimumHeight=dp(44); setPadding(dp(10),dp(6),dp(10),dp(6))
        val lp=LinearLayout.LayoutParams(-2,-2)
        lp.setMargins(dp(3),dp(3),dp(3),dp(3)); layoutParams=lp
        setOnClickListener { click() }
    }
    private fun field(hintText:String, limit:Int=AssistantCore.maxInput)=EditText(this).apply {
        hint=hintText; setTextColor(ink); setHintTextColor(subtle); textSize=15f
        background=shape(panel,10f,Color.rgb(33,82,105))
        setPadding(dp(12),dp(10),dp(12),dp(10)); filters=arrayOf(InputFilter.LengthFilter(limit))
    }
    private fun say(message:String) = Toast.makeText(this,message,Toast.LENGTH_LONG).show()
    private fun changeTab(next:String) {
        stopRecognition()
        input?.let { draft=it.text.toString() }
        tab=next; body.removeAllViews(); chatBox=null; chatScroll=null; input=null; send=null; mic=null
        when(tab) { "Chat"->showChat(); "Memoria"->showMemory(); else->showAgenda() }
        refreshState()
    }
    private fun scrollContent(): LinearLayout {
        val content=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL }
        val scroll=ScrollView(this).apply { isFillViewport=true; addView(content) }
        body.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
        return content
    }
    private fun showChat() {
        val content = scrollContent()
        chatBox=content
        chatScroll=content.parent as? ScrollView
        messages.forEach { appendMessageView(content,it.first,it.second) }
        val voiceRow=horizontal()
        voiceRow.addView(button(if(speakingEnabled) "Voz: sí" else "Voz: no",false) {
            if (!speakingEnabled && !localVoice) { say("No se encontró una voz española instalada sin conexión."); return@button }
            speakingEnabled=!speakingEnabled
            if (!speakingEnabled) tts?.stop()
            changeTab("Chat")
        })
        voiceRow.addView(button("Limpiar chat",false) {
            if(busy) return@button say("Espera a que termine el cálculo.")
            turns.clear(); messages.clear(); changeTab("Chat")
        })
        wakeButton=button(if(WakeService.active) "Detener" else "Hey Jarvis",false) { wakeMenu() }
        voiceRow.addView(wakeButton)
        body.addView(voiceRow)
        val line=horizontal()
        input=field("Pregunta a JARVIS").apply { maxLines=4; setText(draft); setSelection(draft.length) }
        line.addView(input,LinearLayout.LayoutParams(0,-2,1f))
        mic=button("Mic",false){ startRecognition() }
        mic!!.contentDescription="Dictar pregunta con el micrófono"
        line.addView(mic)
        send=button("Enviar"){ sendMessage() }
        line.addView(send)
        body.addView(line)
        chatScroll?.post { chatScroll?.fullScroll(View.FOCUS_DOWN) }
    }
    private fun appendMessageView(container:LinearLayout, role:String, content:String) {
        val bubble=LinearLayout(this).apply {
            orientation=LinearLayout.VERTICAL
            background=shape(if(role=="TÚ") Color.rgb(20,54,70) else panel)
            setPadding(dp(10),dp(7),dp(10),dp(8))
        }
        bubble.addView(text(role,11,cyan,true))
        bubble.addView(text(content,15,ink))
        val lp=LinearLayout.LayoutParams(-1,-2); lp.setMargins(0,dp(5),0,dp(5))
        container.addView(bubble,lp)
    }
    private fun append(role:String, content:String) {
        messages.add(role to content)
        if(messages.size>40) { messages.removeAt(0); chatBox?.removeViewAt(0) }
        chatBox?.let { appendMessageView(it,role,content) }
        chatScroll?.post { chatScroll?.fullScroll(View.FOCUS_DOWN) }
    }
    private fun showDeviceStatus() {
        stopRecognition()
        val memory = android.app.ActivityManager.MemoryInfo()
        (getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager).getMemoryInfo(memory)
        val micAllowed = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        val dictation = when {
            !SpeechRecognizer.isOnDeviceRecognitionAvailable(this) -> "Sin servicio de dictado local"
            !micAllowed -> "Pulsa Mic en el chat para pedir permiso"
            else -> "Servicio local disponible. Prueba Mic en español"
        }
        val model = when {
            busy -> "Procesando en el teléfono"
            modelReady -> "Modelo cargado"
            local.hasModel -> "Pulsa Modelo para cargar el archivo guardado"
            local.includesQwen -> "Pulsa Modelo y elige Preparar Qwen3"
            else -> "Para preguntas abiertas, importa un archivo .litertlm en Modelo"
        }
        val report = listOf(
            "Sin PC ni modelo puedes consultar la hora, tomar notas y crear recordatorios.",
            "IA local · $model",
            "Dictado · $dictation",
            "Voz · " + when {
                !localVoice -> "Sin voz española local detectada por ahora"
                speakingEnabled -> "Lectura activada"
                else -> "Disponible. Pulsa Voz en el chat para activarla"
            },
            "Avisos · " + if (ReminderScheduler.canNotify(this)) "Permitidos" else "Desactivados. Revisa Agenda",
            "RAM disponible · ${memory.availMem / 1_000_000} MB" +
                if (memory.lowMemory || memory.availMem < AssistantCore.minFreeRam) " (insuficiente para cargar la IA)" else "",
            "Espacio libre · ${filesDir.usableSpace / 1_000_000} MB"
        )
        val dialog = AlertDialog.Builder(this).setTitle("Estado de JARVIS")
            .setMessage(report.joinToString("\n\n"))
            .setNegativeButton("Cerrar", null)
        if (!busy) dialog.setPositiveButton("Probar chat") { _, _ ->
            changeTab("Chat")
            val greeting = "Hola JARVIS"
            append("TÚ", greeting)
            reply(greeting, requireNotNull(AssistantCore.direct(greeting, LocalDateTime.now())))
        }
        dialog.show()
    }

    private fun refreshState() {
        if(!::status.isInitialized) return
        status.text=when {
            WakeService.active -> "Escucha local activa · máximo 10 min"
            busy -> "Procesamiento en el dispositivo · espera"
            modelReady -> "IA local preparada · sin servidor"
            local.hasModel -> "Modelo guardado · pulsa Modelo para cargar"
            else -> "Modo básico · sin modelo cargado"
        }
        reactor.state=if(busy) "PENSANDO" else "EN ESPERA"
        send?.isEnabled=!busy; mic?.isEnabled=!busy
        modelButton.isEnabled=!busy
    }
    private fun work(state:String, operation:()->String, done:(String)->Unit) {
        if(busy) return
        busy=true; refreshState(); reactor.state=state
        executor.execute {
            val result=runCatching(operation)
            runOnUiThread {
                if(isDestroyed || isFinishing) return@runOnUiThread
                busy=false
                result.fold(done) { error ->
                    say(error.message?.take(180) ?: "No pudo completarse la operación local.")
                }
                refreshState()
            }
        }
    }
    private fun handleCommand(action: ChatCommand, original: String) {
        when(action) {
            ChatCommand.Notes -> changeTab("Memoria")
            ChatCommand.Agenda -> changeTab("Agenda")
            is ChatCommand.Invalid -> {
                input?.setText(original)
                append("JARVIS",action.reason)
            }
            is ChatCommand.Note, is ChatCommand.Alert -> {
                val alert = action as? ChatCommand.Alert
                val date = alert?.let { DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")
                    .format(Instant.ofEpochMilli(it.due).atZone(ZoneId.systemDefault())) }
                val detail = if(alert == null) (action as ChatCommand.Note).value else
                    alert.task+"\n"+date+"\n"+ if(ReminderScheduler.canNotify(this))
                        "El aviso puede retrasarse." else "Sin notificaciones. Puedes activarlas en Agenda."
                val restore = { input?.setText(original) }
                AlertDialog.Builder(this).setTitle(if(alert==null) "¿Guardar nota?" else "¿Crear recordatorio?")
                    .setMessage(detail).setOnCancelListener { restore() }
                    .setNegativeButton("Cancelar") { _,_ -> restore() }
                    .setPositiveButton("Guardar") { _,_ ->
                        if(alert==null) {
                            if(updateData { it.copy(notes=it.notes+(action as ChatCommand.Note).value) })
                                append("JARVIS","Nota guardada en Memoria.")
                            else restore()
                        } else if(alert.due <= System.currentTimeMillis()) {
                            restore(); say("Ya ha pasado esa hora. Elige otra.")
                        } else {
                            val item=Reminder(UUID.randomUUID().toString(),alert.task,alert.due)
                            if(updateData { it.copy(reminders=it.reminders+item) }) {
                                ReminderScheduler.schedule(this,item)
                                append("JARVIS","Guardado en Agenda para el "+date+".")
                            } else restore()
                        }
                    }.show()
            }
        }
    }

    private fun sendMessage() {
        if(busy) return
        val question=AssistantCore.clean(input?.text?.toString().orEmpty(),AssistantCore.maxInput)
        if(question.isBlank()) return
        input?.setText(""); stopRecognition()
        if(phone?.command(question)==true) return
        val action = Commands.parse(question,java.time.ZonedDateTime.now())
        if (action != null) {
            handleCommand(action,question)
            return
        }
        append("TÚ",question)
        AssistantCore.direct(question,LocalDateTime.now())?.let { reply(question,it); return }
        if(!modelReady) { append("JARVIS","Para preguntas abiertas primero carga un modelo en el menú Modelo."); return }
        val notes=if(notesEnabled) runCatching { PrivateStore.read(this).notes }.getOrElse {
            say("No se pudo leer la memoria cifrada."); emptyList()
        } else emptyList()
        val prompt=AssistantCore.prompt(question,turns.toList(),notes)
        work("PENSANDO",{
            try { local.reply(prompt) } catch (e:Exception) {
                "No he podido completar la generación local. Prueba una pregunta más breve o revisa el modelo."
            }
        }) { answer -> reply(question,answer) }
    }
    private fun reply(question:String, answer:String) {
        append("JARVIS",answer)
        turns.add(Turn(question,answer))
        if(turns.size>6) turns.removeAt(0)
        if(!WakeService.active && !leftScreen && (speakingEnabled || inCall) && localVoice)
            speakLine(answer)
    }
    private fun modelMenu() {
        val options=mutableListOf("Seleccionar archivo de modelo (.litertlm)")
        if(local.includesQwen && !local.hasModel) options.add(0,"Preparar Qwen3")
        if(local.hasModel && !modelReady) options.add("Cargar modelo guardado")
        if(modelReady) options.add("Liberar memoria de IA")
        if(local.hasModel) options.add("Eliminar modelo del teléfono")
        options.add("Información")
        AlertDialog.Builder(this).setTitle("Modelo local")
            .setItems(options.toTypedArray()) { _, i ->
                when(options[i]) {
                    "Preparar Qwen3" -> AlertDialog.Builder(this).setTitle("Qwen3 · 0,6B")
                        .setMessage("La copia local ocupa unos 614 MB adicionales. Funciona sin Internet y puede equivocarse. Si borras la copia, el original seguirá dentro de la app.")
                        .setNegativeButton("Cancelar",null)
                        .setPositiveButton("Preparar") { _,_ ->
                            work("CARGANDO", {
                                local.prepareQwen { bytes ->
                                    runOnUiThread { if(!isDestroyed) status.text="Preparando Qwen3 · ${bytes / 1_000_000} MB" }
                                }
                                "Qwen3 preparado."
                            }) { modelReady=true; say(it) }
                        }.show()
                    "Seleccionar archivo de modelo (.litertlm)" -> {
                        AlertDialog.Builder(this).setTitle("Importar modelo")
                            .setMessage("Selecciona un archivo LiteRT-LM de confianza que tengas autorizado. Se guardará en el espacio privado de JARVIS. No se descargará nada automáticamente.")
                            .setNegativeButton("Cancelar",null).setPositiveButton("Seleccionar") { _,_ ->
                                startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                                    type="*/*"; addCategory(Intent.CATEGORY_OPENABLE)
                                },pickModel)
                            }.show()
                    }
                    "Cargar modelo guardado" -> work("CARGANDO",{local.load();"Modelo cargado."}) { modelReady=true; say(it) }
                    "Liberar memoria de IA" -> work("CARGANDO",{local.close();"Memoria de IA liberada."}) { modelReady=false; say(it) }
                    "Eliminar modelo del teléfono" -> AlertDialog.Builder(this)
                        .setMessage("¿Eliminar el archivo de modelo local? No se borrarán tus notas.")
                        .setNegativeButton("Cancelar",null).setPositiveButton("Eliminar") { _,_ ->
                            modelReady=false
                            work("CARGANDO",{local.remove();"Modelo eliminado."}) { say(it) }
                        }.show()
                    else -> AlertDialog.Builder(this).setTitle("IA 100 % local")
                        .setMessage("LiteRT-LM (CPU). Empieza con un modelo pequeño de 0,6–1B parámetros. La inferencia se realiza en el teléfono. Su rendimiento y compatibilidad dependen del teléfono. Sin modelo solo funcionan las órdenes básicas.")
                        .setPositiveButton("Entendido",null).show()
                }
            }.show()
    }

    @Deprecated("Compatibility activity-result API")
    override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?) {
        super.onActivityResult(requestCode,resultCode,data)
        if(requestCode != pickModel || resultCode != RESULT_OK) return
        val uri=data?.data ?: return
        modelReady=false
        work("CARGANDO",{local.importModel(uri) { bytes ->
            runOnUiThread { if(!isDestroyed) status.text="Importando · ${bytes / 1_000_000} MB" }
        }; "Modelo preparado."}) { modelReady=true; say(it) }
    }

    private fun wakeMenu() {
        val service=Intent(this,WakeService::class.java)
        if(WakeService.active) { stopService(service);return }
        if(busy) return say("Espera a que termine el cálculo.")
        stopRecognition()
        AlertDialog.Builder(this).setTitle("Escuchar durante 10 minutos")
            .setMessage("El micrófono seguirá activo al cambiar de app o bloquear la pantalla. Di Hey Jarvis y haz una pausa. La escucha terminará y recibirás un aviso para continuar. El audio se procesa localmente y no se guarda. Puedes detenerlo desde la notificación.")
            .setNegativeButton("Cancelar",null).setPositiveButton("Activar") { _,_ ->
                val required=mutableListOf(Manifest.permission.RECORD_AUDIO)
                if(Build.VERSION.SDK_INT>=33) required.add(Manifest.permission.POST_NOTIFICATIONS)
                val missing=required.filter { checkSelfPermission(it)!=PackageManager.PERMISSION_GRANTED }
                when {
                    missing.isNotEmpty() -> requestPermissions(missing.toTypedArray(),103)
                    !WakeService.allowed(this) -> say("Activa las notificaciones de escucha y activación para continuar.")
                    !leftScreen -> {
                        tts?.stop()
                        runCatching { startForegroundService(service) }.onFailure { say("No se pudo iniciar la escucha.") }
                    }
                }
            }.show()
    }

    private fun wakeChanged() {
        wakeButton?.text=if(WakeService.active) "Detener" else "Hey Jarvis"
        refreshState()
        if(!WakeService.active && WakeService.detected && !leftScreen) {
            WakeService.detected=false
            changeTab("Chat")
            append("JARVIS","A su servicio, señor. Pulse Mic o escriba su pregunta.")
        }
    }

    private fun startRecognition() {
        nextTurn=null
        if(WakeService.active) return say("Detén primero la escucha de Hey Jarvis.")
        if(busy || tab!="Chat" || leftScreen) return
        if(recognition!=null) { stopRecognition(); return }
        if(!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            say("El reconocimiento sin conexión no está disponible en este dispositivo.");return
        }
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO),requestMic);return
        }
        val emptyAtStart = input?.text.isNullOrBlank()
        tts?.stop()
        try {
            val r=SpeechRecognizer.createOnDeviceSpeechRecognizer(this)
            recognition=r
            r.setRecognitionListener(object:RecognitionListener {
                override fun onReadyForSpeech(params:Bundle?) { if(recognition !== r) return; status.text="Micrófono activo · dicta ahora";reactor.state="ESCUCHANDO" }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB:Float) {}
                override fun onBufferReceived(buffer:ByteArray?) {}
                override fun onEndOfSpeech() { if(recognition !== r) return; status.text="Transcribiendo en el dispositivo…" }
                override fun onError(error:Int) { if(recognition !== r) return; stopRecognition();say("No se pudo transcribir sin conexión. Puedes escribir.") }
                override fun onResults(results:Bundle?) {
                    if(recognition !== r) return
                    val heard=results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                    stopRecognition()
                    if(heard == null || tab!="Chat" || leftScreen || busy) return
                    val request = AssistantCore.voiceRequest(heard) ?: heard.takeIf { inCall }
                    if(emptyAtStart && input?.text.isNullOrBlank() && request != null && request.length <= AssistantCore.maxInput) {
                        input?.setText(request)
                        sendMessage()
                    } else {
                        input?.let { field ->
                            if(field.text.isNotBlank()) field.append(" ")
                            field.append(AssistantCore.clean(heard,AssistantCore.maxInput))
                        }
                    }
                }
                override fun onPartialResults(partialResults:Bundle?) {}
                override fun onEvent(eventType:Int,params:Bundle?) {}
            })
            mic?.text="Parar"
            r.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE,"es-ES")
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true).putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,1))
        } catch (_:Exception) { stopRecognition();say("Reconocimiento local no disponible.") }
    }
    private fun stopRecognition() {
        val r=recognition; recognition=null
        if(r!=null) { runCatching { r.cancel();r.destroy() } }
        mic?.text="Mic"; if(::reactor.isInitialized) refreshState()
    }
    override fun onRequestPermissionsResult(code:Int, permissions:Array<out String>, results:IntArray) {
        super.onRequestPermissionsResult(code,permissions,results)
        if(results.firstOrNull()!=PackageManager.PERMISSION_GRANTED) { say("Permiso no concedido.");return }
        if(code==103) { say("Pulsa Hey Jarvis para iniciar la sesión con los permisos concedidos.");return }
        if(code==requestMic && tab=="Chat") { if(leftScreen) resumeMic=true else startRecognition() }
        if(code==requestNotify) { reschedule(); if(tab=="Agenda") changeTab("Agenda") }
    }

    private fun data(): LocalData? = try { PrivateStore.read(this) }
        catch(_ :Exception) { say("No se pudo leer el almacenamiento privado. No se ha sobrescrito.");null }
    private fun updateData(fn:(LocalData)->LocalData):Boolean = try { PrivateStore.update(this,fn); true }
        catch(_ :Exception) { say("No se pudo guardar. Se conservan tus datos.");false }
    private fun showMemory() {
        val content=scrollContent()
        content.addView(text("Notas privadas",20,ink,true))
        content.addView(Switch(this).apply {
            text="Usar mis notas como contexto en la IA local"; setTextColor(ink); isChecked=notesEnabled
            setOnCheckedChangeListener { _, checked -> notesEnabled=checked }
        })
        val note=field("Escribe una nota para recordar",AssistantCore.maxNote)
        content.addView(note)
        content.addView(button("Guardar nota") {
            val value=AssistantCore.clean(note.text.toString(),AssistantCore.maxNote)
            if(value.isNotEmpty() && updateData { it.copy(notes=it.notes+value) }) changeTab("Memoria")
        })
        val d=data() ?: return
        if(d.notes.isEmpty()) content.addView(text("No hay notas guardadas.",14,subtle))
        d.notes.forEachIndexed { index,string ->
            val row=horizontal()
            row.addView(text(string,15),LinearLayout.LayoutParams(0,-2,1f))
            row.addView(button("Editar",false) {
                val edit=field("Nota",AssistantCore.maxNote).apply { setText(string) }
                AlertDialog.Builder(this).setTitle("Editar nota").setView(edit)
                    .setNegativeButton("Cancelar",null).setPositiveButton("Guardar"){_,_->
                        val v=AssistantCore.clean(edit.text.toString(),AssistantCore.maxNote)
                        if(v.isNotEmpty() && updateData { current ->
                            val list=current.notes.toMutableList()
                            if(list.getOrNull(index)==string) list[index]=v
                            current.copy(notes=list)
                        }) changeTab("Memoria")
                    }.show()
            })
            row.addView(button("Borrar",false) {
                if(updateData { current ->
                    val list=current.notes.toMutableList(); if(list.getOrNull(index)==string) list.removeAt(index)
                    current.copy(notes=list)
                }) changeTab("Memoria")
            })
            content.addView(row)
        }
    }
    private fun showAgenda() {
        val content=scrollContent()
        content.addView(text("Agenda",20,ink,true))
        val enabled=ReminderScheduler.canNotify(this)
        content.addView(text(if(enabled) "Los avisos pueden retrasarse por el ahorro de batería de Android."
            else "Activa las notificaciones para recibir avisos. Las tareas se guardan aunque no concedas permiso.",13,subtle))
        if(!enabled && Build.VERSION.SDK_INT>=33) content.addView(button("Permitir notificaciones",false) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS),requestNotify)
        })
        val description=field("Tarea",AssistantCore.maxNote)
        val minutes=field("Dentro de cuántos minutos (1–10080)",5).apply { inputType=android.text.InputType.TYPE_CLASS_NUMBER;setText("30") }
        content.addView(description);content.addView(minutes)
        content.addView(button("Crear recordatorio") {
            val delay=AssistantCore.validDelay(minutes.text.toString())
            val task=AssistantCore.clean(description.text.toString(),AssistantCore.maxNote)
            if(delay==null || task.isBlank()) return@button say("Introduce una tarea y un plazo válido.")
            val item=Reminder(UUID.randomUUID().toString(), task, System.currentTimeMillis()+delay)
            if(updateData { it.copy(reminders=it.reminders+item) }) {
                ReminderScheduler.schedule(this,item)
                changeTab("Agenda")
            }
        })
        val reminders=data()?.reminders ?: return
        if(reminders.isEmpty()) content.addView(text("No hay recordatorios.",14,subtle))
        reminders.sortedBy { it.due }.forEach { task ->
            val row=horizontal()
            val due=DateTimeFormatter.ofPattern("dd/MM HH:mm").format(Instant.ofEpochMilli(task.due).atZone(ZoneId.systemDefault()))
            row.addView(text("$due · ${if(task.notified) "Avisado" else "Pendiente"}\n${task.description}",14),LinearLayout.LayoutParams(0,-2,1f))
            row.addView(button("Borrar",false) {
                if(updateData { current -> current.copy(reminders=current.reminders.filterNot { it.id==task.id }) }) {
                    ReminderScheduler.cancel(this,task.id);changeTab("Agenda")
                }
            })
            content.addView(row)
        }
    }
    private fun reschedule() {
        if(ReminderScheduler.canNotify(this)) runCatching {
            PrivateStore.read(this).reminders.filterNot { it.notified }.forEach { ReminderScheduler.schedule(this,it) }
        }
    }
    override fun onResume() { super.onResume();leftScreen=false;WakeService.changed=::wakeChanged;wakeChanged();reschedule(); if(resumeMic) { resumeMic=false; startRecognition() } }
    override fun onPause() { leftScreen=true;WakeService.changed=null;stopRecognition();tts?.stop();super.onPause() }
    override fun onStop(){ if(inCall) phoneButton?.performClick(); super.onStop() }
    override fun onDestroy() {
        phone?.close()
        stopRecognition();tts?.stop();tts?.shutdown();tts=null
        executor.execute { runCatching { local.close() } };executor.shutdown();super.onDestroy()
    }
}
