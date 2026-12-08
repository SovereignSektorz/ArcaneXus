package com.arcanexus

import android.content.Intent
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

class LocalOnlyTileService : TileService() {
    override fun onStartListening() {
        super.onStartListening()
        refresh()
    }

    override fun onClick() {
        super.onClick()
        val active = getSharedPreferences(LocalOnlyVpnService.PREFS, MODE_PRIVATE)
            .getBoolean(LocalOnlyVpnService.KEY_ACTIVE, false)
        if (active) {
            stopService(Intent(this, LocalOnlyVpnService::class.java).setAction(LocalOnlyVpnService.ACTION_STOP))
            qsTile?.state = Tile.STATE_INACTIVE
            qsTile?.label = "Normal network"
            qsTile?.updateTile()
        } else {
            val intent = Intent(this, MainActivity::class.java)
                .setAction(LocalOnlyVpnService.ACTION_ENABLE)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            @Suppress("DEPRECATION")
            startActivityAndCollapse(intent)
        }
    }

    private fun refresh() {
        val active = getSharedPreferences(LocalOnlyVpnService.PREFS, MODE_PRIVATE)
            .getBoolean(LocalOnlyVpnService.KEY_ACTIVE, false)
        qsTile?.state = if (active) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        qsTile?.label = if (active) "Local-only" else "Normal network"
        qsTile?.subtitle = if (active) "WAN blocked" else "VPN disconnected"
        qsTile?.updateTile()
    }
}
