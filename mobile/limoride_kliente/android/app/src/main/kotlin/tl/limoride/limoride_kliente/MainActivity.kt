package tl.limoride.limoride_kliente

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.media.AudioAttributes
import android.net.Uri
import android.os.Build
import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity

class MainActivity : FlutterActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        kriaKanalNotifikasaun()
    }

    /**
     * Kanal notifikasaun (Android 8+):
     *  - "pedidu": toka nada pedidu.wav (hanesan telefone), vibra naruk, mosu iha ekran taka
     *  - "jeral": chat no status viajen (nada default telemovel)
     */
    private fun kriaKanalNotifikasaun() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val nm = getSystemService(NotificationManager::class.java) ?: return
        val som = Uri.parse("android.resource://" + packageName + "/" + R.raw.pedidu)
        val audio = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val pedidu = NotificationChannel("pedidu", "Status pedidu", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Toka nada to'o ita haree pedidu"
            setSound(som, audio)
            enableVibration(true)
            vibrationPattern = longArrayOf(0, 700, 200, 700, 200, 700, 200, 700)
            lockscreenVisibility = Notification.VISIBILITY_PUBLIC
            setShowBadge(true)
        }
        val jeral = NotificationChannel("jeral", "Chat no status", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Mensajem chat no status viajen"
            enableVibration(true)
            lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        }
        nm.createNotificationChannel(pedidu)
        nm.createNotificationChannel(jeral)
    }
}
