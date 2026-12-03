package dev.mahdisml.webimmortalguards.net

import android.app.Activity
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat
import dev.mahdisml.webimmortalguards.Strings.package_name
import dev.mahdisml.webimmortalguards.Strings.start_action
import dev.mahdisml.webimmortalguards.Strings.stop_action
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.cancel

class VpnController (private val ctx: Context) {
    private var controllerScope: CoroutineScope? = null

    fun startVpn(mode: String = "default"){
        controllerScope?.cancel("stop")
        val startServiceIntent = Intent(ctx, VpnService::class.java)
        startServiceIntent.action = start_action
        startServiceIntent.putExtra("connection_mode", if (mode == "server") "server" else "default")
        ContextCompat.startForegroundService(ctx, startServiceIntent)
    }
    fun endVpn(){
        controllerScope?.cancel("stop")
        val stopServiceIntent = Intent(ctx, VpnService::class.java)
        stopServiceIntent.action = stop_action
        ContextCompat.startForegroundService(ctx, stopServiceIntent)
    }
    fun isOn(): Boolean {
        return ctx.getSharedPreferences("silangard_vpn_state", Context.MODE_PRIVATE)
            .getBoolean("connection_ready", false)
    }

    fun isRequestedOrReady(): Boolean {
        val state = ctx.getSharedPreferences("silangard_vpn_state", Context.MODE_PRIVATE)
        return state.getBoolean("connection_requested", false) ||
            state.getBoolean("connection_ready", false)
    }
}