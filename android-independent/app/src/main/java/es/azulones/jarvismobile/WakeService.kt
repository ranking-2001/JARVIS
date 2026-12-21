package es.azulones.jarvismobile

import android.app.*
import android.content.Context
import android.content.Intent
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.*
import org.json.JSONObject
import org.vosk.Model
import org.vosk.Recognizer
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.concurrent.Executors

class WakeService : Service() {
    companion object {
        private const val CHANNEL = "wake_session"
        private const val ALERT = "wake_result"
        var active = false
            private set
        var changed: (() -> Unit)? = null
        var detected = false
        data class Power(val percent:Int, val charging:Boolean, val saver:Boolean) {
            val minutes get() = AssistantCore.wakeMinutes(percent,charging,saver)
            val label get() = if(percent in 0..100) "$percent %" else "desconocida"
        }
        fun power(c:Context):Power {
            val battery=c.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
            val policy=c.getSystemService(Context.POWER_SERVICE) as PowerManager
            return Power(battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY),
                battery.isCharging,policy.isPowerSaveMode)
        }
        fun allowed(c: Context): Boolean {
            val manager = c.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(NotificationChannel(CHANNEL,"Escucha local",NotificationManager.IMPORTANCE_LOW))
            manager.createNotificationChannel(NotificationChannel(ALERT,"Activación de JARVIS",NotificationManager.IMPORTANCE_DEFAULT))
            return manager.areNotificationsEnabled() && listOf(CHANNEL, ALERT).all {
                manager.getNotificationChannel(it).importance != NotificationManager.IMPORTANCE_NONE
            }
        }

        @Synchronized fun modelPath(c: Context): String {
            val dir = File(c.noBackupFilesDir,"vosk-en-015")
            if (!dir.isDirectory) {
                val temp = File(c.noBackupFilesDir,"vosk-staging")
                temp.deleteRecursively()
                fun copy(path: String, dest: File) {
                    val names = c.assets.list(path).orEmpty()
                    if (names.isEmpty()) {
                        c.assets.open(path).use { input -> dest.outputStream().use { input.copyTo(it) } }
                    } else {
                        check(dest.mkdirs())
                        names.forEach { copy("$path/$it", File(dest,it)) }
                    }
                }
                copy("wake",temp)
                Files.move(temp.toPath(),dir.toPath(),StandardCopyOption.ATOMIC_MOVE)
            }
            return dir.path
        }
    }

    private var started=0L
    private var initial:Power?=null
    @Volatile private var end=0L
    private fun checkPower() {
        if(finished) return
        val now=SystemClock.elapsedRealtime()
        end=minOf(end,started+power(this).minutes*60_000L)
        if(now>=end) { stopSelf(); return }
        main.postDelayed({ checkPower() },minOf(15_000L,end-now))
    }
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    @Volatile private var finished = false
    private val manager by lazy { getSystemService(NOTIFICATION_SERVICE) as NotificationManager }
    override fun onBind(intent: Intent?) = null

    private fun notification(message: String, listening: Boolean): Notification {
        val open = PendingIntent.getActivity(this,0,Intent(this,MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),PendingIntent.FLAG_IMMUTABLE)
        val builder = Notification.Builder(this,if(listening) CHANNEL else ALERT)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now).setContentTitle("JARVIS")
            .setContentText(message).setContentIntent(open).setOngoing(listening).setAutoCancel(!listening)
        if(listening) {
            val stop = PendingIntent.getService(this,1,Intent(this,WakeService::class.java).setAction("STOP"),PendingIntent.FLAG_IMMUTABLE)
            builder.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
                .addAction(Notification.Action.Builder(null,"Detener",stop).build())
        }
        return builder.build()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, id: Int): Int {
        if(intent?.action=="STOP" || !allowed(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if(active) return START_NOT_STICKY
        try {
            startForeground(781,notification("Preparando escucha local…",true))
        } catch (_: Exception) {
            stopSelf()
            return START_NOT_STICKY
        }
        manager.cancel(782)
        detected=false
        active=true
        changed?.invoke()
        val battery=power(this)
        val limit=minOf(intent?.getIntExtra("minutes",10) ?: 10,battery.minutes)
        if(limit<=0) { stopSelf(); return START_NOT_STICKY }
        initial=battery
        started=SystemClock.elapsedRealtime()
        end=started+limit*60_000L
        checkPower()
        worker.execute {
            val outcome = runCatching { listen() }
            main.post {
                if(!finished) {
                    detected=outcome.getOrNull()==true
                    val text = when {
                        detected -> "Te escuché. Abre el chat para continuar."
                        outcome.isFailure -> "No se pudo escuchar. Revisa el micrófono y el espacio disponible."
                        else -> null
                    }
                    if(text!=null) runCatching { manager.notify(782,notification(text,false)) }
                    stopSelf()
                }
            }
        }
        return START_NOT_STICKY
    }

    private fun listen(): Boolean {
        Model(modelPath(this)).use { model ->
            Recognizer(model,16000f).use { recognizer ->
                if(finished) return false
                val recorder = AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,
                    android.media.AudioFormat.CHANNEL_IN_MONO,android.media.AudioFormat.ENCODING_PCM_16BIT,
                    maxOf(32000,AudioRecord.getMinBufferSize(16000,16,2)))
                try {
                    recorder.startRecording()
                    check(recorder.recordingState==AudioRecord.RECORDSTATE_RECORDING)
                    main.post { if(!finished) manager.notify(781,notification("Micrófono activo · di Hey Jarvis",true)) }
                    val audio=ShortArray(4000)
                    while(!finished && SystemClock.elapsedRealtime()<end) {
                        val count=recorder.read(audio,0,audio.size)
                        check(count>0)
                        if(finished) break
                        if(recognizer.acceptWaveForm(audio,count)) {
                            val words=JSONObject(recognizer.result).optString("text")
                            if(AssistantCore.isWake(words)) return true
                        }
                    }
                } finally { recorder.release() }
            }
        }
        return false
    }

    override fun onDestroy() {
        finished=true
        main.removeCallbacksAndMessages(null)
        worker.shutdownNow()
        initial?.let { before ->
            val seconds=(SystemClock.elapsedRealtime()-started)/1000
            val after=power(this)
            val summary="Última sesión · ${seconds}s · batería del teléfono ${before.label} → ${after.label}"
            getSharedPreferences("energy",MODE_PRIVATE).edit().putString("last",summary).apply()
        }
        active=false
        changed?.invoke()
        super.onDestroy()
    }
}
