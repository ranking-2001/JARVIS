package es.azulones.jarvismobile
import org.junit.Assert.*
import org.junit.Test
import java.time.LocalDateTime

class AssistantCoreTest {
    @Test fun batteryLimits() {
        assertEquals(0,AssistantCore.wakeMinutes(10,false,false))
        assertEquals(0,AssistantCore.wakeMinutes(0,false,true))
        assertEquals(2,AssistantCore.wakeMinutes(11,false,false))
        assertEquals(2,AssistantCore.wakeMinutes(20,false,false))
        assertEquals(10,AssistantCore.wakeMinutes(21,false,false))
        assertEquals(2,AssistantCore.wakeMinutes(90,false,true))
        assertEquals(10,AssistantCore.wakeMinutes(5,true,false))
        assertEquals(2,AssistantCore.wakeMinutes(-1,false,false))
    }

    @Test fun wakeAndHistory() {
        assertTrue(AssistantCore.isWake("Hey Jarvis"))
        assertFalse(AssistantCore.isWake("Hey Jarvisito"))
        assertFalse(AssistantCore.isWake("dije hey jarvis antes"))
        val context=AssistantCore.prompt("sigue",(1..7).map { Turn("tema$it","OK") },emptyList())
        assertFalse(context.contains("tema1"))
        assertTrue(context.indexOf("tema2") in 0 until context.indexOf("tema7"))
    }
    @Test fun spokenPrefix() {
        assertEquals("qué hora es", AssistantCore.voiceRequest(" Hey, Jarvis, qué hora es "))
        assertEquals("Hola JARVIS", AssistantCore.voiceRequest("Ey Jarvis!"))
        assertNull(AssistantCore.voiceRequest("Hey Jarvisito"))
        assertNull(AssistantCore.voiceRequest("Dije hey jarvis antes"))
        assertNull(AssistantCore.voiceRequest("Anota algo"))
    }
    private val now = LocalDateTime.of(2026,12,21,11,25)
    @Test fun recognizesSpanishPunctuation() {
        assertEquals("Son las 11:25.", AssistantCore.direct("¿QUÉ HORA ES?",now))
        assertEquals("Hoy es 21/12/2026.",AssistantCore.direct("qué fecha es",now))
    }
    @Test fun noFalseCommands() {
        assertNull(AssistantCore.direct("explica qué hora es en China",now))
        assertNull(AssistantCore.direct("dame una noticia actual",now))
    }
    @Test fun validReminderBoundaries() {
        assertEquals(60_000L,AssistantCore.validDelay("1")!!)
        assertEquals(604_800_000L,AssistantCore.validDelay("10080")!!)
        for(v in listOf("0","-1","10081","x","2147483648")) assertNull(AssistantCore.validDelay(v))
    }
    @Test fun modelBoundsAndDisk() {
        assertFalse(AssistantCore.modelSizeOk(0))
        assertTrue(AssistantCore.modelSizeOk(613_722_264L))
        assertFalse(AssistantCore.modelSizeOk(1_600_000_001L))
        assertTrue(AssistantCore.diskOk(1_000_000_000L,613_722_264L))
        assertFalse(AssistantCore.diskOk(650_000_000L,613_722_264L))
    }
    @Test fun contextBoundedAndMemoryExplicit() {
        val history=(0..7).map { Turn("question$it","answer$it") }
        val prompt=AssistantCore.prompt("new",history,listOf("nota"))
        assertFalse(prompt.contains("question0"))
        assertTrue(prompt.contains("question4"))
        assertTrue(prompt.contains("Notas del usuario"))
        assertFalse(AssistantCore.prompt("new",history,emptyList()).contains("Notas del usuario"))
        assertTrue(AssistantCore.prompt("a".repeat(9000),listOf(Turn("b".repeat(9000),"c".repeat(9000))),listOf("d".repeat(9000))).length<1550)
    }
    @Test fun cleansHiddenControlText() {
        assertEquals("ab",AssistantCore.clean("a\u0000b",5))
        assertEquals("abc",AssistantCore.clean("abcdef",3))
    }
}
