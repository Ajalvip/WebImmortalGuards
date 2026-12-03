package dev.mahdisml.webimmortalguards.net

import android.os.ParcelFileDescriptor
import android.util.Log
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.IOException
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Handles only IPv4 UDP DNS packets addressed to the VPN's virtual DNS server.
 * All other device traffic remains on Android's normal network route.
 */
class DnsPacketForwarder(
    private val descriptor: ParcelFileDescriptor,
    private val resolver: (ByteArray) -> ByteArray?,
    private val onFailure: (Exception) -> Unit
) {
    private val running = AtomicBoolean(false)
    private var worker: Thread? = null

    fun start(): Boolean {
        if (!running.compareAndSet(false, true)) return false
        worker = Thread({
            try {
                val input = FileInputStream(descriptor.fileDescriptor)
                val output = FileOutputStream(descriptor.fileDescriptor)
                val packet = ByteArray(32767)
                while (running.get()) {
                    val count = input.read(packet)
                    if (count < 0) break
                    if (count == 0) continue
                    val query = extractDnsQuery(packet, count) ?: continue
                    val answer = try { resolver(query) } catch (error: Exception) {
                        Log.w("SilanGuard", "DNS-over-HTTPS query failed", error)
                        null
                    } ?: continue
                    val response = buildDnsResponse(packet, count, answer) ?: continue
                    output.write(response)
                }
            } catch (error: Exception) {
                if (running.get()) onFailure(error)
            } finally {
                running.set(false)
            }
        }, "SilanGuard-DNS-TUN").apply {
            isDaemon = true
            start()
        }
        return true
    }

    fun stop() {
        running.set(false)
        worker?.interrupt()
        worker = null
    }

    private fun extractDnsQuery(packet: ByteArray, length: Int): ByteArray? {
        if (length < 28) return null
        val version = (packet[0].toInt() ushr 4) and 0x0f
        val headerLength = (packet[0].toInt() and 0x0f) * 4
        if (version != 4 || headerLength < 20 || length < headerLength + 8) return null
        if ((packet[9].toInt() and 0xff) != 17) return null
        val fragment = u16(packet, 6)
        if ((fragment and 0x3fff) != 0) return null
        val totalLength = u16(packet, 2)
        if (totalLength > length || totalLength < headerLength + 8) return null
        val udpOffset = headerLength
        if (u16(packet, udpOffset + 2) != 53) return null
        val udpLength = u16(packet, udpOffset + 4)
        if (udpLength < 8 || udpOffset + udpLength > totalLength) return null
        val dnsStart = udpOffset + 8
        if (dnsStart >= udpOffset + udpLength) return null
        return packet.copyOfRange(dnsStart, udpOffset + udpLength)
    }

    private fun buildDnsResponse(original: ByteArray, length: Int, dns: ByteArray): ByteArray? {
        if (dns.size < 12 || length < 28) return null
        val ipHeaderLength = (original[0].toInt() and 0x0f) * 4
        if (ipHeaderLength < 20 || length < ipHeaderLength + 8) return null
        val udpOffset = ipHeaderLength
        val udpLength = 8 + dns.size
        val totalLength = ipHeaderLength + udpLength
        if (totalLength > 65535) return null

        val response = ByteArray(totalLength)
        System.arraycopy(original, 0, response, 0, ipHeaderLength)
        response[2] = (totalLength ushr 8).toByte()
        response[3] = totalLength.toByte()
        response[8] = 64
        response[10] = 0
        response[11] = 0
        for (i in 0..3) {
            response[12 + i] = original[16 + i]
            response[16 + i] = original[12 + i]
        }
        val ipChecksum = checksum(response, ipHeaderLength)
        response[10] = (ipChecksum ushr 8).toByte()
        response[11] = ipChecksum.toByte()

        response[udpOffset] = original[udpOffset + 2]
        response[udpOffset + 1] = original[udpOffset + 3]
        response[udpOffset + 2] = original[udpOffset]
        response[udpOffset + 3] = original[udpOffset + 1]
        response[udpOffset + 4] = (udpLength ushr 8).toByte()
        response[udpOffset + 5] = udpLength.toByte()
        response[udpOffset + 6] = 0
        response[udpOffset + 7] = 0
        System.arraycopy(dns, 0, response, udpOffset + 8, dns.size)
        return response
    }

    private fun u16(bytes: ByteArray, offset: Int): Int =
        ((bytes[offset].toInt() and 0xff) shl 8) or (bytes[offset + 1].toInt() and 0xff)

    private fun checksum(bytes: ByteArray, length: Int): Int {
        var sum = 0L
        var index = 0
        while (index + 1 < length) {
            sum += ((bytes[index].toInt() and 0xff) shl 8) or (bytes[index + 1].toInt() and 0xff)
            index += 2
        }
        if (index < length) sum += (bytes[index].toInt() and 0xff) shl 8
        while ((sum ushr 16) != 0L) sum = (sum and 0xffff) + (sum ushr 16)
        return sum.inv().toInt() and 0xffff
    }
}
