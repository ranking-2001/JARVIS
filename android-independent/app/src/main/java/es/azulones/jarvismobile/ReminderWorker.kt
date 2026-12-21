package es.azulones.jarvismobile

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.work.*
import java.util.concurrent.TimeUnit

object ReminderScheduler {
    const val channelId = "jarvis_reminders"

    fun canNotify(context: Context): Boolean {
        return (Build.VERSION.SDK_INT < 33 || context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
            PackageManager.PERMISSION_GRANTED) && context.getSystemService(NotificationManager::class.java).areNotificationsEnabled()
    }
    fun channel(context: Context) {
        context.getSystemService(NotificationManager::class.java).createNotificationChannel(
            NotificationChannel(channelId, "Recordatorios de JARVIS", NotificationManager.IMPORTANCE_DEFAULT))
    }
    fun schedule(context: Context, reminder: Reminder) {
        if (reminder.notified || !canNotify(context)) return
        val work = OneTimeWorkRequest.Builder(ReminderWorker::class.java)
            .setInputData(workDataOf("id" to reminder.id))
            .setInitialDelay((reminder.due - System.currentTimeMillis()).coerceAtLeast(0), TimeUnit.MILLISECONDS)
            .build()
        WorkManager.getInstance(context).enqueueUniqueWork("reminder-" + reminder.id, ExistingWorkPolicy.KEEP, work)
    }
    fun cancel(context: Context, id: String) {
        WorkManager.getInstance(context).cancelUniqueWork("reminder-" + id)
        context.getSystemService(NotificationManager::class.java).cancel(id, 1)
    }
}

class ReminderWorker(context: Context, params: WorkerParameters) : Worker(context, params) {
    override fun doWork(): Result {
        val id = inputData.getString("id") ?: return Result.failure()
        return try {
            val item = PrivateStore.read(applicationContext).reminders.firstOrNull { it.id == id && !it.notified }
                ?: return Result.success()
            if (!ReminderScheduler.canNotify(applicationContext)) return Result.success()
            ReminderScheduler.channel(applicationContext)
            val open = PendingIntent.getActivity(applicationContext, 0, Intent(applicationContext, MainActivity::class.java),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            // Generic notification; text remains encrypted inside the app.
            val notification = Notification.Builder(applicationContext, ReminderScheduler.channelId)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("Recordatorio de JARVIS")
                .setContentText("Tienes una tarea pendiente. Abre Agenda para verla.")
                .setVisibility(Notification.VISIBILITY_PRIVATE)
                .setContentIntent(open).setAutoCancel(true).build()
            applicationContext.getSystemService(NotificationManager::class.java).notify(id, 1, notification)
            PrivateStore.update(applicationContext) { d ->
                d.copy(reminders = d.reminders.map { if (it.id == item.id) it.copy(notified = true) else it })
            }
            Result.success()
        } catch (_: Exception) { if (runAttemptCount >= 2) Result.failure() else Result.retry() }
    }
}
