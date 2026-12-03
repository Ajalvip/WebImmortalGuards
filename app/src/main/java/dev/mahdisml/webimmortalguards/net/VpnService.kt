package dev.mahdisml.webimmortalguards.net

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.PendingIntent.FLAG_IMMUTABLE
import android.app.PendingIntent.FLAG_UPDATE_CURRENT
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.VpnService
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.ParcelFileDescriptor
import android.util.Log
import androidx.core.app.NotificationCompat
import dev.mahdisml.webimmortalguards.MainActivity
import dev.mahdisml.webimmortalguards.R
import dev.mahdisml.webimmortalguards.Strings.app_name
import dev.mahdisml.webimmortalguards.Strings.channel_id
import dev.mahdisml.webimmortalguards.Strings.dns_address
import dev.mahdisml.webimmortalguards.Strings.home_text_on
import dev.mahdisml.webimmortalguards.Strings.package_name
import dev.mahdisml.webimmortalguards.Strings.start_action
import dev.mahdisml.webimmortalguards.Strings.stop_action
import dev.mahdisml.webimmortalguards.Strings.vpn_address
import java.io.IOException

class VpnService : VpnService() {

    private val vpnAdapter = VpnAdapter()
    private var vpnInterface: ParcelFileDescriptor? = null
    @Volatile private var starting = false
    private val mainHandler = Handler(Looper.getMainLooper())
    private var readinessAttempts = 0
    private var dnsForwarder: DnsPacketForwarder? = null

    private val readinessCheck = object : Runnable {
        override fun run() {
            if (vpnInterface == null) return
            if (vpnAdapter.isOn()) {
                val currentInterface = vpnInterface ?: return
                if (dnsForwarder == null) {
                    val forwarder = DnsPacketForwarder(
                        currentInterface,
                        { query -> vpnAdapter.resolveDnsQuery(query) }
                    ) { error ->
                        mainHandler.post {
                            if (vpnInterface != null) {
                                Log.e("SilanGuard", "DNS packet forwarder stopped unexpectedly", error)
                                setConnectionRequested(false)
                                stopVpn(clearRequestedState = false)
                                stopSelf()
                            }
                        }
                    }
                    if (!forwarder.start()) {
                        Log.e("SilanGuard", "Unable to start DNS packet forwarder")
                        setConnectionRequested(false)
                        stopVpn(clearRequestedState = false)
                        stopSelf()
                        return
                    }
                    dnsForwarder = forwarder
                }
                setConnectionReady(true)
                Log.i("SilanGuard", "DNS-only VPN interface and DoH resolver are ready")
                return
            }
            readinessAttempts += 1
            if (readinessAttempts >= 80) {
                Log.e("SilanGuard", "DoH resolver did not become ready within 20 seconds")
                setConnectionRequested(false)
                stopVpn(clearRequestedState = false)
                stopSelf()
            } else {
                mainHandler.postDelayed(this, 250L)
            }
        }
    }

    private val statePreferences by lazy {
        getSharedPreferences("silangard_vpn_state", MODE_PRIVATE)
    }

    private fun setConnectionRequested(requested: Boolean) {
        statePreferences.edit().putBoolean("connection_requested", requested).commit()
    }

    private fun isConnectionRequested(): Boolean {
        return statePreferences.getBoolean("connection_requested", false)
    }

    private fun setConnectionReady(ready: Boolean) {
        statePreferences.edit().putBoolean("connection_ready", ready).commit()
    }

    override fun onCreate() {
        super.onCreate()
        // Do not start the tunnel here. The incoming command decides the action.
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            start_action -> startVpn(startId, intent?.getStringExtra("connection_mode"))
            stop_action -> {
                setConnectionRequested(false)
                stopVpn(clearRequestedState = false)
                stopSelfResult(startId)
                return START_NOT_STICKY
            }
            null -> {
                // Android may recreate a sticky foreground service after process death.
                // Restore only if the user had explicitly enabled the connection.
                if (isConnectionRequested()) {
                    Log.i("SilanGuard", "Restoring VPN service after system process restart")
                    startVpn(startId)
                } else {
                    stopSelfResult(startId)
                    return START_NOT_STICKY
                }
            }
            else -> {
                stopSelfResult(startId)
                return START_NOT_STICKY
            }
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onTaskRemoved(rootIntent: Intent?) {
        // Removing the activity from Recents is not an explicit disconnect request.
        // Keep the foreground VPN service running.
        Log.i("SilanGuard", "App task removed; keeping VPN foreground service active")
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        // Preserve the user's requested state so START_STICKY can restore the service.
        stopVpn(clearRequestedState = false)
        super.onDestroy()
    }

    @Synchronized
    private fun stopVpn(clearRequestedState: Boolean = true) {
        if (clearRequestedState) setConnectionRequested(false)
        mainHandler.removeCallbacks(readinessCheck)
        readinessAttempts = 0
        setConnectionReady(false)
        starting = false
        dnsForwarder?.stop()
        dnsForwarder = null
        vpnAdapter.stop()

        val currentInterface = vpnInterface
        vpnInterface = null
        try {
            currentInterface?.close()
        } catch (error: IOException) {
            Log.w("SilanGuard", "Failed to close VPN interface", error)
        }

        try {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } catch (error: Exception) {
            Log.w("SilanGuard", "Failed to remove VPN notification", error)
        }
    }

    @Synchronized
    private fun startVpn(startId: Int, requestedMode: String? = null) {
        if (vpnInterface != null || starting) return
        starting = true
        // Persist the user's explicit request before configuring the tunnel so a
        // system process restart cannot lose the desired state during startup.
        setConnectionRequested(true)
        setConnectionReady(false)

        try {
            if (VpnService.prepare(this) != null) {
                throw SecurityException("VPN permission has not been granted by the user")
            }

            val channel = NotificationChannel(
                channel_id,
                app_name,
                NotificationManager.IMPORTANCE_DEFAULT
            )
            val manager = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(channel)

            val launchIntent = packageManager.getLaunchIntentForPackage(package_name)
                ?: Intent(this, MainActivity::class.java)
            val pendingIntent = PendingIntent.getActivity(
                this,
                0,
                launchIntent,
                FLAG_IMMUTABLE or FLAG_UPDATE_CURRENT
            )

            val notification = NotificationCompat.Builder(this, channel_id)
                .setContentTitle(app_name)
                .setSmallIcon(R.drawable.notification_logo)
                .setLargeIcon(BitmapFactory.decodeResource(resources, R.drawable.notification_logo))
                .setContentText(home_text_on)
                .setContentIntent(pendingIntent)
                .setOngoing(true)
                .build()

            startForeground(1, notification)

            val builder = Builder()
                .setSession(app_name)
                .setUnderlyingNetworks(null)
                .setMetered(false)
                .addDisallowedApplication(package_name)
                .addAddress(vpn_address, 32)
                .addDnsServer(dns_address)
                .addRoute(dns_address, 32)

            val establishedInterface = builder.establish()
                ?: throw IllegalStateException("Android refused to establish the VPN interface")

            vpnInterface = establishedInterface
            val mode = requestedMode ?: statePreferences.getString("connection_mode", "default") ?: "default"
            statePreferences.edit().putString("connection_mode", mode).commit()
            vpnAdapter.start(mode)
            setConnectionRequested(true)
            starting = false
            readinessAttempts = 0
            mainHandler.postDelayed(readinessCheck, 250L)
        } catch (error: Exception) {
            Log.e("SilanGuard", "VPN service startup failed", error)
            setConnectionRequested(false)
            vpnAdapter.stop()
            try {
                vpnInterface?.close()
            } catch (closeError: IOException) {
                Log.w("SilanGuard", "Failed to close VPN interface after startup error", closeError)
            }
            vpnInterface = null
            starting = false
            try {
                stopForeground(STOP_FOREGROUND_REMOVE)
            } catch (foregroundError: Exception) {
                Log.w("SilanGuard", "Failed to remove foreground state after startup error", foregroundError)
            }
            stopSelfResult(startId)
        }
    }

    fun isOn(): Boolean = vpnInterface != null && !starting && vpnAdapter.isOn()
}
