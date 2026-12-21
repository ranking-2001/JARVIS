package es.azulones.jarvismobile

import android.content.ComponentName
import android.net.Uri
import android.os.Bundle
import android.telecom.*

class Line : ConnectionService() {
    companion object {
        private var current: Connection? = null
        private var owner: Power? = null
        private val address = Uri.parse("jarvis:assistant")
        fun start(p: Power, incoming: Boolean) {
            check(owner == null)
            val a=p.activity
            val handle=PhoneAccountHandle(ComponentName(a,Line::class.java),"jarvis")
            val telecom=a.getSystemService(TelecomManager::class.java)!!
            telecom.registerPhoneAccount(PhoneAccount.builder(handle,"JARVIS")
                .setCapabilities(PhoneAccount.CAPABILITY_SELF_MANAGED)
                .setSupportedUriSchemes(listOf("jarvis")).build())
            owner=p
            try {
                if(incoming) telecom.addNewIncomingCall(handle,Bundle().apply {
                    putParcelable(TelecomManager.EXTRA_INCOMING_CALL_ADDRESS,address)
                }) else telecom.placeCall(address,Bundle().apply {
                    putParcelable(TelecomManager.EXTRA_PHONE_ACCOUNT_HANDLE,handle)
                })
            } catch(e:Exception) { owner=null; throw e }
        }
        fun end(p:Power) {
            if(owner!==p) return
            owner=null
            val old=current
            current=null
            old?.setDisconnected(DisconnectCause(DisconnectCause.LOCAL))
            old?.destroy()
            p.ended()
        }
        fun answer(p:Power) {
            if(owner===p) current?.onAnswer()
        }
    }

    private fun connect(incoming:Boolean):Connection {
        val p=owner ?: return Connection.createFailedConnection(DisconnectCause(DisconnectCause.CANCELED))
        if(current!=null) return Connection.createFailedConnection(DisconnectCause(DisconnectCause.BUSY))
        val c=object:Connection(){
            override fun onDisconnect() { if(current===this) end(p) }
            override fun onReject() = onDisconnect()
            override fun onAbort() = onDisconnect()
            override fun onAnswer() {
                if(current!==this || state==STATE_ACTIVE) return
                setActive()
                p.answered()
            }
            override fun onAnswer(videoState:Int) = onAnswer()
            override fun onShowIncomingCallUi() { if(current===this) p.ring() }
        }
        current=c
        c.setConnectionProperties(Connection.PROPERTY_SELF_MANAGED)
        c.setAudioModeIsVoip(true)
        c.setAddress(address,TelecomManager.PRESENTATION_ALLOWED)
        c.setCallerDisplayName("JARVIS",TelecomManager.PRESENTATION_ALLOWED)
        if(incoming) c.setRinging() else {
            c.setDialing()
            p.activity.window.decorView.post { if(current===c) c.onAnswer() }
        }
        return c
    }
    override fun onCreateOutgoingConnection(account:PhoneAccountHandle?,request:ConnectionRequest?)=connect(false)
    override fun onCreateIncomingConnection(account:PhoneAccountHandle?,request:ConnectionRequest?)=connect(true)
    override fun onCreateIncomingConnectionFailed(account:PhoneAccountHandle?,request:ConnectionRequest?) { owner?.let { end(it) } }
    override fun onCreateOutgoingConnectionFailed(account:PhoneAccountHandle?,request:ConnectionRequest?) { owner?.let { end(it) } }
}
