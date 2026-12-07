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
     * Kanal notifikasaun (Android 8+) tuir nada ne'ebé uza-na'in hili (hanesan pájina Nada web).
     * Server haruka ba kanal: pedidu_<nada> (pedidu foun, toka repete), status_<nada> (status pedidu),
     * chat_<nada> (mensajem chat). 'la_iha' = vibra de'it. Kanal 'pedidu' / 'jeral' = default.
     */
    private fun kriaKanalNotifikasaun() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val nm = getSystemService(NotificationManager::class.java) ?: return
        val audio = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()

        fun som(naran: String): Uri? {
            val id = resources.getIdentifier(naran, "raw", packageName)
            return if (id == 0) null else Uri.parse("android.resource://$packageName/$id")
        }

        fun kanal(id: String, naran: String, somNaran: String?, vibra: LongArray) {
            val k = NotificationChannel(id, naran, NotificationManager.IMPORTANCE_HIGH)
            k.enableVibration(true)
            k.vibrationPattern = vibra
            k.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
            if (somNaran == null) k.setSound(null, null) else som(somNaran)?.let { k.setSound(it, audio) }
            nm.createNotificationChannel(k)
        }

        val naruk = longArrayOf(0, 700, 200, 700, 200, 700, 200, 700)
        val badak = longArrayOf(0, 400, 150, 400)
        kanal("pedidu", "Pedidu foun", "pedidu", naruk)
        kanal("jeral", "Chat no status", "nada_sinu", badak)
        for (n in listOf("klasiku", "sinu", "marimba", "alarme", "kmaan", "dijital", "la_iha")) {
            val semSom = n == "la_iha"
            kanal("pedidu_$n", "Pedidu foun ($n)", if (semSom) null else "pedidu_$n", naruk)
            kanal("status_$n", "Status pedidu ($n)", if (semSom) null else "nada_$n", badak)
            kanal("chat_$n", "Chat ($n)", if (semSom) null else "nada_$n", badak)
        }
    }
}
