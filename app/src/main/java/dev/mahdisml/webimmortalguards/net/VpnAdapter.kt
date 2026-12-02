package dev.mahdisml.webimmortalguards.net

import android.util.Log
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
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

    @Volatile
    private var stopRequested = false

    @Synchronized
    fun start() {
        if (pythonJob?.isActive == true) return

        stopRequested = false
        pythonJob = scope.launch {
            try {
                val module = Python.getInstance().getModule("smlwb")
                pythonModule = module

                // A stop can arrive while the Python module is being initialized.
                if (stopRequested) {
                    module.callAttr("stop")
                    return@launch
                }

                module.callAttr("main")
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e("SilanGuard", "Python proxy engine failed", error)
            } finally {
                pythonModule = null
                pythonJob = null
            }
        }
    }

    @Synchronized
    fun stop() {
        stopRequested = true
        try {
            pythonModule?.callAttr("stop")
        } catch (error: Exception) {
            Log.w("SilanGuard", "Python proxy shutdown request failed", error)
        }
        pythonJob?.cancel()
        pythonModule = null
        pythonJob = null
    }

    fun isOn(): Boolean {
        return pythonJob?.isActive == true && pythonModule != null && !stopRequested
    }
}
