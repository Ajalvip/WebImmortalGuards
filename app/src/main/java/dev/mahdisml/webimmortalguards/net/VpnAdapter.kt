package dev.mahdisml.webimmortalguards.net

import android.util.Log
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.CoroutineStart
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class VpnAdapter {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    @Volatile
    private var pythonJob: Job? = null

    @Volatile
    private var pythonModule: PyObject? = null

    private var generation = 0L

    @Synchronized
    fun start(mode: String = "default") {
        if (pythonJob?.isActive == true) return

        generation += 1
        val runGeneration = generation
        val job = scope.launch(start = CoroutineStart.LAZY) {
            try {
                val module = Python.getInstance().getModule("smlwb")
                val shouldStart = synchronized(this@VpnAdapter) {
                    if (generation == runGeneration) {
                        module.callAttr("reset")
                        module.callAttr("configure_connection_mode", if (mode == "server") "server" else "default")
                        pythonModule = module
                        true
                    } else {
                        false
                    }
                }

                if (!shouldStart) {
                    module.callAttr("stop")
                    return@launch
                }

                module.callAttr("main")
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e("SilanGuard", "Python proxy engine failed", error)
            } finally {
                synchronized(this@VpnAdapter) {
                    if (generation == runGeneration) {
                        pythonModule = null
                        pythonJob = null
                    }
                }
            }
        }

        pythonJob = job
        job.start()
    }

    @Synchronized
    fun stop() {
        generation += 1
        val module = pythonModule
        pythonModule = null
        val job = pythonJob
        pythonJob = null

        try {
            module?.callAttr("stop")
        } catch (error: Exception) {
            Log.w("SilanGuard", "Python proxy shutdown request failed", error)
        }
        job?.cancel()
    }

    fun resolveDnsQuery(query: ByteArray): ByteArray? {
        val module = pythonModule ?: return null
        if (pythonJob?.isActive != true) return null
        return try {
            module.callAttr("resolve_dns_wire", query).toJava(ByteArray::class.java)
        } catch (error: Exception) {
            Log.w("SilanGuard", "DoH DNS packet resolution failed", error)
            null
        }
    }

    @Synchronized
    fun isOn(): Boolean {
        if (pythonJob?.isActive != true) return false
        val module = pythonModule ?: return false
        return try {
            module.callAttr("is_ready").toBoolean()
        } catch (error: Exception) {
            Log.w("SilanGuard", "Unable to read Python proxy readiness", error)
            false
        }
    }
}
