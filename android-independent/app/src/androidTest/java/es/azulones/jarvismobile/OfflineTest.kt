package es.azulones.jarvismobile

import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.action.ViewActions.*
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.espresso.matcher.ViewMatchers.*
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.Assert.*

@RunWith(AndroidJUnit4::class)
class OfflineTest {
    @Test fun localWakeModelAndConsent() {
        val context=androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().targetContext
        if(context.assets.list("")!!.contains("wake")) {
            org.vosk.Model(WakeService.modelPath(context)).use { m ->
                val samples=androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().context.assets
                val results=listOf(125,155,180).map { speed ->
                    val bytes=samples.open("$speed.pcm").use { it.readBytes() }
                    val buffer=java.nio.ByteBuffer.wrap(bytes).order(java.nio.ByteOrder.LITTLE_ENDIAN).asShortBuffer()
                    val pcm=ShortArray(4000)
                    val words=mutableListOf<String>()
                    org.vosk.Recognizer(m,16000f).use { recognizer ->
                        while(buffer.hasRemaining()) {
                            val count=minOf(buffer.remaining(),pcm.size)
                            buffer.get(pcm,0,count)
                            if(recognizer.acceptWaveForm(pcm,count)) {
                                words.add(org.json.JSONObject(recognizer.result).optString("text"))
                            }
                        }
                    }
                    words.joinToString(" ")
                }
                assertTrue("Synthetic wake results $results",results.any { AssistantCore.isWake(it) })
                org.vosk.Recognizer(m,16000f).use { r ->
                    r.acceptWaveForm(ShortArray(16000),16000)
                    assertFalse(AssistantCore.isWake(org.json.JSONObject(r.finalResult).optString("text")))
                }
            }
        }
        ActivityScenario.launch(MainActivity::class.java).use {
            onView(withText("Hey Jarvis")).perform(click())
            onView(withText("Cancelar")).perform(click())
            assertFalse(WakeService.active)
        }
    }
    private fun submit(value:String) {
        onView(withHint("Pregunta a JARVIS")).perform(replaceText(value),closeSoftKeyboard())
        onView(withText("Enviar")).perform(click())
    }
    @Test fun testChatPreservesDraft() {
        ActivityScenario.launch(MainActivity::class.java).use {
            onView(withHint("Pregunta a JARVIS")).perform(replaceText("Mi borrador"), closeSoftKeyboard())
            onView(withText("Estado")).perform(click())
            onView(withText("Estado de JARVIS")).check(matches(isDisplayed()))
            onView(withText("Probar chat")).perform(click())
            onView(withText("A su servicio. ¿En qué puedo ayudarle, señor?")).check(matches(isDisplayed()))
            onView(withHint("Pregunta a JARVIS")).check(matches(withText("Mi borrador")))
        }
    }
    @Test fun confirmCancelAndReopen() {
        ActivityScenario.launch(MainActivity::class.java).use { activity ->
            submit("Anota prueba privada")
            onView(withText("Cancelar")).perform(click())
            activity.onActivity { assertTrue(PrivateStore.read(it).notes.isEmpty()) }
            submit("Anota prueba privada")
            onView(withText("Guardar")).perform(click())
            submit("Recuerdame en 30 minutos estudiar")
            onView(withText("Guardar")).perform(click())
            activity.recreate()
            activity.onActivity {
                val data = PrivateStore.read(it)
                assertEquals(listOf("prueba privada"),data.notes)
                assertEquals("estudiar",data.reminders.single().description)
                assertFalse(it.getSharedPreferences("private_data",0).all.toString().contains("prueba privada"))
            }
            onView(withText("Memoria")).perform(click())
            onView(withText("prueba privada")).check(matches(isDisplayed()))
            onView(withText("Borrar")).perform(click())
            onView(withText("Agenda")).perform(click())
            onView(withText("Borrar")).perform(scrollTo(),click())
            activity.onActivity { assertEquals(LocalData(),PrivateStore.read(it)) }
        }
    }
}
