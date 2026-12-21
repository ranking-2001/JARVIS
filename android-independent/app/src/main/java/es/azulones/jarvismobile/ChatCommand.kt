package es.azulones.jarvismobile

import java.time.ZonedDateTime
import java.time.LocalTime
import java.time.DateTimeException

sealed interface ChatCommand {
    data class Note(val value: String): ChatCommand
    data class Alert(val task: String, val due: Long): ChatCommand
    data class Invalid(val reason: String): ChatCommand
    object Notes: ChatCommand
    object Agenda: ChatCommand
}

object Commands {
    private val prefix = Regex("""^jarvis[,\s]+""",RegexOption.IGNORE_CASE)
    private val note = Regex("""^(?:guarda (?:una )?nota|anota|nota:|recuerda que)[:\s]+(.+)$""", RegexOption.IGNORE_CASE)
    private val request = Regex("""^(?:recu[eé]rdame|av[ií]same)\b""",RegexOption.IGNORE_CASE)
    private val delay = Regex("""^(?:dentro de|en)\s+([0-9]+|un|una)\s+(minutos?|min|horas?|h)\s+(.+)$""",RegexOption.IGNORE_CASE)
    private val clock = Regex("""^(?:(hoy|ma[ñn]ana)\s+)?a las?\s+([0-9]{1,2}):([0-9]{2})\s+(.+)$""",RegexOption.IGNORE_CASE)
    private const val usage = "Prueba «Recuérdame en 30 minutos estudiar» o «Recuérdame mañana a las 18:00 ir a pádel»."
    private fun invalid() = ChatCommand.Invalid(usage)
    private fun valid(text: String) = text.isNotBlank() && text.length <= AssistantCore.maxNote

    fun parse(raw: String, now: ZonedDateTime): ChatCommand? {
        val text = raw.trim().replaceFirst(prefix, "").trim().replace(Regex("""\s+""")," ")
        when(text.lowercase().trim('¿','?','.', '!')) {
            "mis notas","ver notas","abre memoria" -> return ChatCommand.Notes
            "mis recordatorios","mi agenda","abre agenda","ver agenda" -> return ChatCommand.Agenda
        }
        note.matchEntire(text)?.let {
            val value = it.groupValues[1].trim()
            return if(valid(value)) ChatCommand.Note(value) else ChatCommand.Invalid("La nota debe tener entre 1 y 240 caracteres.")
        }
        if(!request.containsMatchIn(text)) return null
        val body = text.replaceFirst(request,"").trim()
        delay.matchEntire(body)?.let {
            val (quantity,unit,task) = it.destructured
            val count = when(quantity.lowercase()) {
                "una","un" -> 1
                else -> quantity.toIntOrNull() ?: return invalid()
            }
            if(count !in 1..10080 || !valid(task)) return invalid()
            val minutes = if(unit.startsWith("h",true)) count * 60 else count
            val millis = AssistantCore.validDelay(minutes.toString()) ?: return invalid()
            return ChatCommand.Alert(task,now.toInstant().toEpochMilli()+millis)
        }
        clock.matchEntire(body)?.let {
            val (day,hour,minute,task) = it.destructured
            if(!valid(task)) return invalid()
            val time = try { LocalTime.of(hour.toInt(),minute.toInt()) } catch(_:DateTimeException) { return invalid() }
            val date = now.toLocalDate().plusDays(if(day.startsWith("ma",true)) 1L else 0L)
            var due = date.atTime(time).atZone(now.zone)
            if(!due.isAfter(now) && day.isEmpty()) due = date.plusDays(1).atTime(time).atZone(now.zone)
            if(!due.isAfter(now) || due.toLocalTime()!=time)
                return ChatCommand.Invalid("Esa hora ha pasado o no existe para esa fecha. Elige otra hora.")
            return ChatCommand.Alert(task,due.toInstant().toEpochMilli())
        }
        return invalid()
    }
}
