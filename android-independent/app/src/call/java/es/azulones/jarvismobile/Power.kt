package es.azulones.jarvismobile

import android.app.AlertDialog
import android.hardware.biometrics.BiometricManager.Authenticators
import android.hardware.biometrics.BiometricPrompt
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.widget.*
import java.net.*
import java.text.Normalizer
import java.util.concurrent.Executors

class Power(val activity:MainActivity):PhonePanel {
    private val vault=Vault(activity)
    private val ui=Handler(Looper.getMainLooper())
    private val worker=Executors.newSingleThreadExecutor()
    private var auth:CancellationSignal?=null
    private var pending=false
    private var ringing:AlertDialog?=null
    private var busy=false
    private var session=0
    private var live=false
    private var started=0L
    private val timer=object:Runnable {
        override fun run(){
            if(!live) return
            val n=(android.os.SystemClock.elapsedRealtime()-started)/1000
            activity.callLabel("Colgar  ·  %02d:%02d".format(n/60,n%60))
            ui.postDelayed(this,1000)
        }
    }
    private fun report(s:String)=activity.callReport(s)
    override fun menu(){
        if(live || pending){ Line.end(this); return }
        AlertDialog.Builder(activity).setTitle("JARVIS  ·  Acer Aspire")
            .setItems(arrayOf("Llamar a JARVIS · voz y micrófono","Despertar por Wi-Fi","Comprobar el Acer",
                "Despertar mediante VPN","Diagnóstico de red","Configurar mi Acer","Olvidar configuración")){_,i->
                when(i){
                    0-> dial(false)
                    1-> authorize(false)
                    2-> perform(2)
                    3-> authorize(true)
                    4-> perform(4)
                    5-> setup()
                    6-> if(!busy) { vault.clear(); report("Datos de conexión borrados.") }
                }
            }.show()
    }
    private fun config()=runCatching { vault.read() }.getOrElse { List(5){""} }
    private fun setup(){
        val values=config()
        val box=LinearLayout(activity).apply { orientation=LinearLayout.VERTICAL; setPadding(36,16,36,16) }
        box.addView(TextView(activity).apply { text="Para despertar en casa basta la MAC de la Wi-Fi del Acer. El estado y el acceso remoto requieren agentes opcionales. Usa claves distintas." })
        val fields=listOf("MAC Wi-Fi del portátil","IP privada del Acer","Clave del Acer","IP VPN del intermediario","Clave del intermediario").mapIndexed { i,name->
            box.addView(TextView(activity).apply { text=name })
            EditText(activity).apply {
                inputType=InputType.TYPE_CLASS_TEXT or (if(i==2 || i==4) InputType.TYPE_TEXT_VARIATION_PASSWORD else InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS)
                isSingleLine=true
                isSaveEnabled=false
                setText(values[i])
                box.addView(this)
            }
        }
        val d=AlertDialog.Builder(activity).setTitle("Vincular Acer").setView(ScrollView(activity).apply { addView(box) })
            .setNegativeButton("Cancelar",null).setPositiveButton("Guardar",null).show()
        d.window?.addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE)
        d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            val v=fields.map { it.text.toString().trim() }
            runCatching {
                Wake.mac(v[0])
                for(i in listOf(1,3)) if(v[i].isNotEmpty() || v[i+1].isNotEmpty()){
                    Wake.host(v[i])
                    require(v[i+1].matches(Regex("[a-f0-9]{64}"))) { "Indica la clave de 64 caracteres del agente." }
                }
                require(v[2].isEmpty() || v[2]!=v[4]) { "Usa claves distintas." }
                vault.save(v)
                d.dismiss()
                report("Acer guardado. Ya puedes probar la reactivación.")
            }.onFailure { Toast.makeText(activity,it.message ?: "No se pudo guardar",Toast.LENGTH_LONG).show() }
        }
    }
    override fun command(raw:String):Boolean {
        val text=Normalizer.normalize(raw.lowercase(),Normalizer.Form.NFD)
            .replace(Regex("\\p{M}"),"").replace(Regex("[¿?¡!.,]"),"").trim()
            .replace(Regex("^(?:(?:hey|ey) )?jarvis +"),"")
        return when {
            text.matches(Regex("(enciende|despierta|reactiva) (mi |el )?(ordenador|portatil|pc|acer)( en remoto)?")) -> { authorize(text.endsWith(" en remoto")); true }
            text in listOf("estado del pc","comprueba mi ordenador","esta encendido mi ordenador","comprueba si mi ordenador esta encendido") -> { perform(2);true }
            text in listOf("llama a jarvis","llamar a jarvis") -> { dial(false);true }
            live && text in listOf("cuelga","colgar","termina la llamada") -> { Line.end(this);true }
            else -> false
        }
    }
    private fun dial(incoming:Boolean){
        if(pending || live || activity.isFinishing || activity.isDestroyed) return
        if(WakeService.active){ report("Detén Hey Jarvis antes de llamar.");return }
        pending=true
        activity.callLabel("Cancelar llamada")
        val id=++session
        try {
            Line.start(this,incoming)
            ui.postDelayed({ if(pending && id==session) Line.end(this) },30000)
        } catch(e:Exception){ ended() }
    }
    fun ring(){
        ringing=AlertDialog.Builder(activity).setTitle("JARVIS · Acer disponible")
            .setMessage("El agente del ordenador ha respondido. ¿Quieres hablar con JARVIS en el móvil?")
            .setPositiveButton("Contestar"){_,_->Line.answer(this)}
            .setNegativeButton("Rechazar"){_,_->Line.end(this)}
            .setOnCancelListener { Line.end(this) }.show()
    }
    fun answered(){
        ringing?.dismiss()
        pending=false
        live=true
        started=android.os.SystemClock.elapsedRealtime()
        timer.run()
        activity.callGreeting()
    }
    fun ended(){
        val connected=live
        session++
        pending=false
        live=false
        ringing?.dismiss()
        ringing=null
        ui.removeCallbacks(timer)
        activity.callLabel(null)
        if(!activity.isDestroyed) report(if(connected) "Llamada finalizada." else "La llamada no se ha conectado.")
    }
    private fun authorize(remote:Boolean){
        if(busy || auth!=null) return
        val v=config()
        if(v[0].isBlank() || (remote && v[3].isBlank())){ setup(); return }
        val signal=CancellationSignal()
        auth=signal
        try {
            BiometricPrompt.Builder(activity).setTitle(if(remote) "Despertar Acer por VPN" else "Despertar Acer por Wi-Fi")
                .setSubtitle("Confirma el envío de la señal de reactivación")
                .setAllowedAuthenticators(Authenticators.BIOMETRIC_STRONG or Authenticators.DEVICE_CREDENTIAL)
                .build().authenticate(signal,activity.mainExecutor,object:BiometricPrompt.AuthenticationCallback(){
                    override fun onAuthenticationSucceeded(result:BiometricPrompt.AuthenticationResult){
                        if(auth!==signal) return
                        auth=null
                        perform(if(remote) 3 else 1)
                    }
                    override fun onAuthenticationError(code:Int,message:CharSequence){
                        if(auth===signal){auth=null;report("Sin autorización. No se envió la señal.")}
                    }
                })
        } catch(e:Exception){ auth=null;report("Configura el bloqueo seguro del teléfono para autorizar el envío.") }
    }
    private fun local(send:String?):String {
        val cm=activity.getSystemService(ConnectivityManager::class.java)!!
        val net=cm.activeNetwork ?: error("No hay red activa.")
        val caps=cm.getNetworkCapabilities(net)
        check(caps?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)==true && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN)){
            "Conecta el móvil directamente a la Wi-Fi doméstica para el envío local."
        }
        val link=cm.getLinkProperties(net)?.linkAddresses?.firstOrNull { it.address is Inet4Address && it.address.isSiteLocalAddress }
            ?: error("No se encontró una dirección IPv4 doméstica.")
        val dest=Wake.broadcast(link.address,link.prefixLength)
        if(send==null) return "Wi-Fi disponible · difusión ${dest.hostAddress} · UDP 9. Esto no confirma que el portátil pueda despertar."
        DatagramSocket().use { socket ->
            net.bindSocket(socket)
            socket.broadcast=true
            val bytes=Wake.packet(send)
            repeat(3){socket.send(DatagramPacket(bytes,bytes.size,dest,9));Thread.sleep(100)}
        }
        return "Señal enviada por Wi-Fi."
    }
    private fun perform(mode:Int){
        if(busy){ report("Hay una comprobación en curso.");return }
        val v=config()
        if(mode==2 && v[1].isBlank()){ report("Para comprobar el estado, configura la IP y clave del agente del Acer.");return }
        busy=true
        val callback=mode!=2 && mode!=4 && !live
        worker.execute {
            fun post(text:String,done:Boolean=true,ring:Boolean=false){
                ui.post {
                    if(activity.isDestroyed || activity.isFinishing) return@post
                    if(done) busy=false
                    report(text)
                    if(ring && callback && activity.hasWindowFocus()) dial(true)
                }
            }
            try {
                if(mode==4){ post(local(null));return@execute }
                if(mode!=2){
                    if(mode==3){
                        val cm=activity.getSystemService(ConnectivityManager::class.java)!!
                        check(cm.getNetworkCapabilities(cm.activeNetwork)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN)==true){
                            "Conecta primero la VPN privada del teléfono."
                        }
                    }
                    val result=if(mode==1) local(v[0]) else {
                        check(Wake.request(v[3],39451,v[4],v[0],true)){"El intermediario no confirmó el envío."}
                        "El intermediario confirmó el envío."
                    }
                    if(v[1].isBlank()){post("$result Estado sin verificar. Comprueba el Acer.");return@execute}
                    post("$result Comprobando el agente del Acer…",false)
                }
                repeat(if(mode==2) 1 else 12){
                    if(mode!=2) Thread.sleep(2500)
                    val ok=try { Wake.request(v[1],39450,v[2],v[0],false) } catch(e:java.io.IOException){false}
                    if(ok){ post("El agente del Acer responde ahora.",true,true);return@execute }
                }
                post("El Acer no responde. Puede estar suspendido, sin red o con el agente cerrado.")
            } catch(e:InterruptedException){ Thread.currentThread().interrupt() }
              catch(e:IllegalStateException){post(e.message ?: "Red no disponible.")}
              catch(e:Exception){post("No se pudo confirmar la operación. Revisa la red, las claves y los permisos.")}
        }
    }
    override fun close(){
        val s=auth
        auth=null
        s?.cancel()
        Line.end(this)
        worker.shutdownNow()
        ui.removeCallbacksAndMessages(null)
    }
}
internal fun createPanel(activity:MainActivity):PhonePanel? = Power(activity)
