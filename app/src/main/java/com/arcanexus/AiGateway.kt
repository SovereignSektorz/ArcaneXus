package com.arcanexus

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

data class AiProvider(
    val id: String,
    val label: String,
    val endpoint: String,
    val model: String,
    val kind: String
)

data class AiMessage(val role: String, val content: String)

object AiGateway {
    val providers = listOf(
        AiProvider("llamacpp", "llama.cpp · local", "http://127.0.0.1:1131/v1/chat/completions", "qwen-edge-0.5b", "openai"),
        AiProvider("ollama", "Ollama · local", "http://127.0.0.1:11434/api/chat", "qwen2.5:1.5b", "ollama"),
        AiProvider("openai", "OpenAI · GPT", "https://api.openai.com/v1/chat/completions", "gpt-4.1-mini", "openai"),
        AiProvider("anthropic", "Anthropic · Claude", "https://api.anthropic.com/v1/messages", "claude-sonnet-4-20250514", "anthropic"),
        AiProvider("gemini", "Google · Gemini", "https://generativelanguage.googleapis.com/v1beta", "gemini-2.5-flash", "gemini"),
        AiProvider("openrouter", "OpenRouter · Model Hub", "https://openrouter.ai/api/v1/chat/completions", "openai/gpt-4.1-mini", "openai"),
        AiProvider("groq", "Groq", "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile", "openai"),
        AiProvider("deepseek", "DeepSeek", "https://api.deepseek.com/chat/completions", "deepseek-chat", "openai"),
        AiProvider("mistral", "Mistral", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest", "openai"),
        AiProvider("xai", "xAI · Grok", "https://api.x.ai/v1/chat/completions", "grok-3-mini", "openai"),
        AiProvider("perplexity", "Perplexity", "https://api.perplexity.ai/chat/completions", "sonar", "openai"),
        AiProvider("custom", "Custom · OpenAI-compatible", "https://your-endpoint.example/v1/chat/completions", "your-model", "openai")
    )

    suspend fun ask(
        context: Context,
        provider: AiProvider,
        model: String,
        endpoint: String,
        apiKey: String,
        history: List<AiMessage>
    ): String = withContext(Dispatchers.IO) {
        require(history.isNotEmpty()) { "Enter a message first." }
        val url = when (provider.kind) {
            "gemini" -> "${endpoint.trimEnd('/')}/models/${model}:generateContent?key=${URLEncoder.encode(apiKey, "UTF-8")}"
            else -> endpoint
        }
        val body = when (provider.kind) {
            "ollama" -> JSONObject().put("model", model).put("stream", false).put(
                "messages", JSONArray().apply { history.forEach { put(JSONObject().put("role", it.role).put("content", it.content)) } }
            )
            "anthropic" -> JSONObject().put("model", model).put("max_tokens", 2048).put(
                "messages", JSONArray().apply { history.filter { it.role != "system" }.forEach { put(JSONObject().put("role", it.role).put("content", it.content)) } }
            ).put("system", history.firstOrNull { it.role == "system" }?.content ?: "You are a helpful assistant.")
            "gemini" -> JSONObject().put("contents", JSONArray().apply {
                history.filter { it.role != "system" }.forEach { m ->
                    put(JSONObject().put("role", if (m.role == "assistant") "model" else "user")
                        .put("parts", JSONArray().put(JSONObject().put("text", m.content))))
                }
            }).put("systemInstruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text",
                history.firstOrNull { it.role == "system" }?.content ?: "You are a helpful assistant."))))
            else -> JSONObject().put("model", model).put("stream", false).put(
                "messages", JSONArray().apply { history.forEach { put(JSONObject().put("role", it.role).put("content", it.content)) } }
            )
        }

        val conn = (URL(url).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 12000
            readTimeout = 120000
            doOutput = true
            setRequestProperty("Content-Type", "application/json")
            setRequestProperty("Accept", "application/json")
            when (provider.kind) {
                "anthropic" -> {
                    setRequestProperty("x-api-key", apiKey)
                    setRequestProperty("anthropic-version", "2023-06-01")
                }
                "gemini" -> Unit
                else -> if (apiKey.isNotBlank()) setRequestProperty("Authorization", "Bearer $apiKey")
            }
        }
        try {
            conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val status = conn.responseCode
            val stream = if (status in 200..299) conn.inputStream else conn.errorStream
            val raw = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) {
                val detail = runCatching { JSONObject(raw).optJSONObject("error")?.optString("message") ?: raw }.getOrDefault(raw)
                throw IllegalStateException("HTTP $status: ${detail.take(500)}")
            }
            val json = JSONObject(raw)
            when (provider.kind) {
                "ollama" -> json.optJSONObject("message")?.optString("content")
                "anthropic" -> json.optJSONArray("content")?.let { arr ->
                    (0 until arr.length()).mapNotNull { arr.optJSONObject(it)?.optString("text") }.joinToString("\n")
                }
                "gemini" -> json.optJSONArray("candidates")?.optJSONObject(0)?.optJSONObject("content")
                    ?.optJSONArray("parts")?.optJSONObject(0)?.optString("text")
                else -> json.optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content")
            }?.takeIf { it.isNotBlank() } ?: throw IllegalStateException("Provider returned no text response.")
        } finally {
            conn.disconnect()
        }
    }

    fun loadProfile(context: Context, provider: AiProvider): Pair<String, String> {
        val prefs = context.getSharedPreferences("ai_profiles", Context.MODE_PRIVATE)
        val storedModel = prefs.getString("${provider.id}.model", provider.model) ?: provider.model
        val storedEndpoint = prefs.getString("${provider.id}.endpoint", provider.endpoint) ?: provider.endpoint
        val migrateLocalProfile = provider.id == "llamacpp" &&
            (storedEndpoint.contains("127.0.0.1:8080") || storedModel.startsWith("/"))
        val model = if (migrateLocalProfile) provider.model else storedModel
        val endpoint = if (migrateLocalProfile) provider.endpoint else storedEndpoint
        if (migrateLocalProfile) {
            prefs.edit().putString("${provider.id}.model", model)
                .putString("${provider.id}.endpoint", endpoint).apply()
        }
        return model to endpoint
    }

    fun loadConversation(context: Context, providerId: String): List<AiMessage> {
        val raw = context.getSharedPreferences("ai_conversations", Context.MODE_PRIVATE)
            .getString(providerId, null) ?: return emptyList()
        return runCatching {
            val rows = JSONArray(raw)
            (0 until rows.length()).mapNotNull { index ->
                rows.optJSONObject(index)?.let { row ->
                    val role = row.optString("role")
                    val content = row.optString("content")
                    if (role in setOf("system", "user", "assistant") && content.isNotBlank()) {
                        AiMessage(role, content)
                    } else null
                }
            }.takeLast(80)
        }.getOrDefault(emptyList())
    }

    fun saveConversation(context: Context, providerId: String, messages: List<AiMessage>) {
        val rows = JSONArray()
        messages.takeLast(80).forEach { message ->
            rows.put(JSONObject().put("role", message.role).put("content", message.content))
        }
        context.getSharedPreferences("ai_conversations", Context.MODE_PRIVATE).edit()
            .putString(providerId, rows.toString())
            .apply()
    }

    fun clearConversation(context: Context, providerId: String) {
        context.getSharedPreferences("ai_conversations", Context.MODE_PRIVATE).edit()
            .remove(providerId)
            .apply()
    }

    fun saveProfile(context: Context, providerId: String, model: String, endpoint: String) {
        context.getSharedPreferences("ai_profiles", Context.MODE_PRIVATE).edit()
            .putString("${providerId}.model", model)
            .putString("${providerId}.endpoint", endpoint)
            .apply()
    }

    fun saveKey(context: Context, providerId: String, value: String) {
        val encrypted = encrypt(value)
        context.getSharedPreferences("ai_secure", Context.MODE_PRIVATE).edit()
            .putString(providerId, Base64.encodeToString(encrypted, Base64.NO_WRAP)).apply()
    }

    fun loadKey(context: Context, providerId: String): String {
        val encoded = context.getSharedPreferences("ai_secure", Context.MODE_PRIVATE).getString(providerId, null) ?: return ""
        return runCatching { decrypt(Base64.decode(encoded, Base64.NO_WRAP)) }.getOrDefault("")
    }

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val alias = "ArcaneXus.AiGateway.AES"
        (store.getKey(alias, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true)
            .build())
        return generator.generateKey()
    }

    private fun encrypt(value: String): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(value.toByteArray(Charsets.UTF_8))
        return cipher.iv + encrypted
    }

    private fun decrypt(value: ByteArray): String {
        require(value.size > 12) { "Invalid encrypted credential." }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, value.copyOfRange(0, 12)))
        return String(cipher.doFinal(value.copyOfRange(12, value.size)), Charsets.UTF_8)
    }
}
