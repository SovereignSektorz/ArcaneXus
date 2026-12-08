package com.arcanexus

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.net.IpPrefix
import android.net.VpnService
import android.os.Build
import android.os.ParcelFileDescriptor
import android.content.pm.ServiceInfo
import android.service.quicksettings.TileService
import java.io.FileInputStream
import java.io.FileOutputStream
import java.net.Socket
import java.net.InetAddress
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.concurrent.thread

/**
 * Fail-closed local-only VPN. IPv4 and IPv6 WAN packets enter the TUN and are
 * dropped; IPv4 DNS receives an explicit NXDOMAIN. Loopback is excluded so
 * Termux-hosted local AI endpoints remain reachable. No upstream sockets exist.
 */
class LocalOnlyVpnService : VpnService() {
    companion object {
        const val ACTION_START = "com.arcanexus.vpn.START_LOCAL_ONLY"
        const val ACTION_STOP = "com.arcanexus.vpn.STOP"
        const val ACTION_ENABLE = "com.arcanexus.vpn.ENABLE"
        const val PREFS = "arcanexus_vpn"
        const val KEY_ACTIVE = "local_only_active"
        private const val CHANNEL = "arcanexus_local_vpn"
        private const val NOTIFICATION_ID = 1121
    }

    private var tun: ParcelFileDescriptor? = null
    private val running = AtomicBoolean(false)
    private var worker: Thread? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (running.get()) return START_STICKY
        startForegroundCompat()
        val builder = Builder()
            .setSession("ArcaneXus Local-only")
            .setMtu(1500)
            .addAddress("10.77.0.1", 32)
            .addAddress("fd77::1", 128)
            .addDnsServer(InetAddress.getByName("10.77.0.2"))
            .addRoute(InetAddress.getByName("0.0.0.0"), 1)
            .addRoute(InetAddress.getByName("128.0.0.0"), 1)
            .addRoute(InetAddress.getByName("::"), 0)

        // Android 13+ supports explicit route exclusions. Loopback remains
        // outside the VPN, preserving localhost services in Termux and apps.
        if (Build.VERSION.SDK_INT >= 33) {
            builder.excludeRoute(IpPrefix(InetAddress.getByName("127.0.0.0"), 8))
            builder.excludeRoute(IpPrefix(InetAddress.getByName("::1"), 128))
        }

        tun = builder.establish()
        if (tun == null) {
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return START_NOT_STICKY
        }
        running.set(true)
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(KEY_ACTIVE, true).apply()
        updateTile(this)
        worker = thread(name = "ArcaneXus-VPN-TUN", isDaemon = true) { packetLoop() }
        return START_STICKY
    }

    private fun startForegroundCompat() {
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(
                NotificationChannel(CHANNEL, "ArcaneXus local-only VPN", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val open = PendingIntent.getActivity(
            this, 1121, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val notification = if (Build.VERSION.SDK_INT >= 26) {
            Notification.Builder(this, CHANNEL)
        } else {
            @Suppress("DEPRECATION") Notification.Builder(this)
        }.setSmallIcon(android.R.drawable.stat_sys_warning)
            .setContentTitle("ArcaneXus · Local-only routing")
            .setContentText("WAN traffic blocked; localhost AI services remain available")
            .setContentIntent(open)
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun packetLoop() {
        val fd = tun ?: return
        try {
            FileInputStream(fd.fileDescriptor).use { input ->
                FileOutputStream(fd.fileDescriptor).use { output ->
                    val buffer = ByteArray(32767)
                    while (running.get()) {
                        val count = input.read(buffer)
                        if (count <= 0) continue
                        val packet = buffer.copyOf(count)
                        // IPv4 DNS is answered inside the TUN. Fragments,
                        // TCP, other UDP and all IPv6 are intentionally dropped.
                        if ((packet[0].toInt() ushr 4) == 4) {
                            dnsNxDomain(packet)?.let { response ->
                                output.write(response)
                                output.flush()
                            }
                        }
                    }
                }
            }
        } catch (_: Exception) {
            // Closing the TUN during stop is expected.
        }
    }

    /**
     * Any future upstream socket must be protected before connect(). Current
     * implementation intentionally creates no upstream sockets.
     */
    fun protectUpstream(socket: Socket): Boolean = protect(socket)

    private fun dnsNxDomain(p: ByteArray): ByteArray? {
        if (p.size < 28 || (p[0].toInt() and 0x0f) != 5) return null
        val total = u16(p, 2)
        if (total < 28 || total > p.size) return null
        val frag = u16(p, 6)
        if ((frag and 0x3fff) != 0 || (p[9].toInt() and 0xff) != 17) return null
        val ihl = (p[0].toInt() and 0x0f) * 4
        if (total < ihl + 8 + 12) return null
        val udp = ihl
        val srcPort = u16(p, udp)
        val dstPort = u16(p, udp + 2)
        val udpLen = u16(p, udp + 4)
        if (dstPort != 53 || udpLen < 20 || udp + udpLen > total) return null
        val dns = udp + 8
        val qd = u16(p, dns + 4)
        if (qd < 1) return null
        var cursor = dns + 12
        var nameBytes = 0
        while (cursor < udp + udpLen) {
            val n = p[cursor].toInt() and 0xff
            cursor++
            nameBytes++
            if (n == 0) break
            if ((n and 0xc0) != 0 || n > 63 || cursor + n > udp + udpLen) return null
            cursor += n
            nameBytes += n
            if (nameBytes > 255) return null
        }
        if (cursor + 4 > udp + udpLen) return null
        cursor += 4
        val question = p.copyOfRange(dns + 12, cursor)
        val id = p.copyOfRange(dns, dns + 2)
        val queryFlags = u16(p, dns + 2)
        val flags = 0x8003 or (queryFlags and 0x0100)
        val dnsReply = ByteArray(12 + question.size)
        id.copyInto(dnsReply, 0)
        put16(dnsReply, 2, flags)
        put16(dnsReply, 4, 1)
        question.copyInto(dnsReply, 12)

        val srcIp = p.copyOfRange(12, 16)
        val dstIp = p.copyOfRange(16, 20)
        val reply = ByteArray(20 + 8 + dnsReply.size)
        reply[0] = 0x45
        put16(reply, 2, reply.size)
        put16(reply, 4, u16(p, 4))
        put16(reply, 6, 0x4000)
        reply[8] = 64
        reply[9] = 17
        dstIp.copyInto(reply, 12)
        srcIp.copyInto(reply, 16)
        put16(reply, 10, checksum(reply, 0, 20))
        put16(reply, 20, 53)
        put16(reply, 22, srcPort)
        put16(reply, 24, 8 + dnsReply.size)
        dnsReply.copyInto(reply, 28)
        // Zero UDP checksum is valid for IPv4.
        return reply
    }

    private fun u16(b: ByteArray, i: Int) = ((b[i].toInt() and 255) shl 8) or (b[i + 1].toInt() and 255)
    private fun put16(b: ByteArray, i: Int, v: Int) {
        b[i] = (v ushr 8).toByte()
        b[i + 1] = v.toByte()
    }
    private fun checksum(b: ByteArray, offset: Int, length: Int): Int {
        var sum = 0L
        var i = offset
        while (i + 1 < offset + length) {
            sum += (((b[i].toInt() and 255) shl 8) or (b[i + 1].toInt() and 255)).toLong()
            i += 2
        }
        if (i < offset + length) sum += (b[i].toInt() and 255).toLong() shl 8
        while ((sum ushr 16) != 0L) sum = (sum and 0xffff) + (sum ushr 16)
        return sum.inv().toInt() and 0xffff
    }

    override fun onDestroy() {
        running.set(false)
        runCatching { tun?.close() }
        tun = null
        worker = null
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(KEY_ACTIVE, false).apply()
        stopForeground(STOP_FOREGROUND_REMOVE)
        updateTile(this)
        super.onDestroy()
    }

    private fun updateTile(context: Context) {
        runCatching {
            TileService.requestListeningState(
                context, android.content.ComponentName(context, LocalOnlyTileService::class.java)
            )
        }
    }
}
