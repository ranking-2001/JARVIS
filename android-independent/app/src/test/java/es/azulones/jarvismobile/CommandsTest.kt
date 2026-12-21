package es.azulones.jarvismobile

import org.junit.Test
import org.junit.Assert.*
import java.time.ZonedDateTime

class CommandsTest {
    private val now = ZonedDateTime.parse("2026-12-21T17:15:00+01:00[Europe/Madrid]")
    private fun parse(s:String) = Commands.parse(s,now)
    private fun due(s:String) = (parse(s) as ChatCommand.Alert).due
    @Test fun noteAndNavigation() {
        assertEquals(ChatCommand.Note("Historia"),parse("JARVIS, anota Historia"))
        assertEquals(ChatCommand.Notes,parse("Mis notas"))
        assertEquals(ChatCommand.Agenda,parse("Mi agenda"))
    }
    @Test fun relative() {
        assertEquals(now.plusMinutes(30).toInstant().toEpochMilli(),due("Recuérdame en 30 minutos ir a pádel"))
        assertEquals(now.plusHours(1).toInstant().toEpochMilli(),due("Avisame dentro de una hora estudiar"))
    }
    @Test fun explicitDate() {
        assertEquals(now.plusDays(1).withHour(18).withMinute(0).toInstant().toEpochMilli(),
            due("Recuérdame mañana a las 18:00 estudiar"))
        assertTrue(parse("Recuérdame hoy a las 12:00 estudiar") is ChatCommand.Invalid)
    }
    @Test fun rollover() {
        assertEquals(now.plusDays(1).withHour(9).toInstant().toEpochMilli(),due("Avísame a las 9:15 estudiar"))
    }
    @Test fun badTimes() {
        for(time in listOf("en 0 minutos","en 169 horas","a las 24:00","en 9999999999999 horas","a las 12:61"))
            assertTrue(parse("Recuérdame "+time+" estudiar") is ChatCommand.Invalid)
    }
    @Test fun springGap() {
        assertTrue(Commands.parse("Avísame mañana a las 02:30 estudiar",
            ZonedDateTime.parse("2026-03-28T17:15:00+01:00[Europe/Madrid]")) is ChatCommand.Invalid)
    }
    @Test fun neverInferAction() {
        assertNull(parse("Explica la frase anota esto"))
        assertNull(parse("¿Cómo creo un recordatorio?"))
        assertTrue(parse("Anota "+"a".repeat(241)) is ChatCommand.Invalid)
    }
}
