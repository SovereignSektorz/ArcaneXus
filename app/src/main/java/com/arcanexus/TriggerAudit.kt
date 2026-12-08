package com.arcanexus

import android.content.Context
import android.util.Log
import org.json.JSONObject
import java.io.File
import java.time.Instant

/**
 * Local, append-only diagnostic trail.
 * This logger records observations and decisions; it never executes actions.
 */
object TriggerAudit {
    private const val TAG = "ArcaneXusAudit"
    private const val FILE_NAME = "trigger-audit.jsonl"

    @Synchronized
    fun record(
        context: Context,
        source: String,
        event: String,
        reason: String,
        decision: String = "OBSERVED_ONLY",
        details: Map<String, String> = emptyMap()
    ) {
        val row = JSONObject().apply {
            put("timestamp", Instant.now().toString())
            put("source", source)
            put("event", event)
            put("reason", reason)
            put("decision", decision)
            put("details", JSONObject(details))
        }.toString()
        runCatching {
            File(context.filesDir, FILE_NAME).appendText(row + "\n")
        }.onFailure {
            Log.e(TAG, "Unable to append audit event", it)
        }
        Log.i(TAG, row)
    }
}
