package com.arcanexus

import android.app.Application
import android.content.Intent
import android.net.VpnService
import android.os.Bundle
import android.view.KeyEvent
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

class ArcaneXusApp : Application()

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        TriggerAudit.record(this, "APP", "LAUNCH", "Main activity created")
        setContent { MaterialTheme(colorScheme = darkColorScheme()) { DevAdminApp() } }
        handleVpnIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleVpnIntent(intent)
    }

    private fun handleVpnIntent(intent: Intent?) {
        if (intent?.action != LocalOnlyVpnService.ACTION_ENABLE) return
        val consent = VpnService.prepare(this)
        if (consent != null) {
            @Suppress("DEPRECATION")
            startActivityForResult(consent, 1121)
        } else {
            startLocalOnlyVpn()
        }
    }

    @Suppress("DEPRECATION")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 1121 && resultCode == RESULT_OK) startLocalOnlyVpn()
    }

    private fun startLocalOnlyVpn() {
        val service = Intent(this, LocalOnlyVpnService::class.java)
            .setAction(LocalOnlyVpnService.ACTION_START)
        startForegroundService(service)
        TriggerAudit.record(this, "NETWORK_MODE", "LOCAL_ONLY_REQUESTED", "User approved local-only VPN")
    }

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount == 0) {
            val assessment = MorningStarCouncil.assessHardwareEvent(event.keyCode)
            TriggerAudit.record(
                this,
                "HARDWARE_KEY",
                "KEY_DOWN",
                "Council assessment: ${assessment.summary}",
                decision = assessment.summary,
                details = mapOf(
                    "keyCode" to event.keyCode.toString(),
                    "deviceId" to event.deviceId.toString(),
                    "councilVotes" to assessment.votes.joinToString(";") { "${it.core}=${it.decision}(${it.reason})" }
                )
            )
        }
        return super.dispatchKeyEvent(event)
    }
}

val VOID = Color(0xFF020208)
val PANEL = Color(0xFF0A0A12)
val PANEL2 = Color(0xFF12121E)
val GOLD = Color(0xFFF59E0B)
val MORNING = Color(0xFFFBBF24)
val CYAN = Color(0xFFFFD166)
val CRIMSON = Color(0xFFFF4C4C)
val GEMINI_GRAD = Brush.horizontalGradient(listOf(Color(0xFF4796E3), Color(0xFF9177C7), Color(0xFFD96570)))

data class PostItem(val id: Int, val author: String, val body: String, val likes: Int, val isGemini: Boolean = false)
data class UserNode(val handle: String, val role: String, val status: String)

@Composable
fun MorningStarAvatar(size: Int = 52) {
    Box(Modifier.size(size.dp), contentAlignment = Alignment.Center) {
        Box(
            Modifier.size(size.dp).background(Color(0xFFFFEBDC), CircleShape).border(2.dp, GOLD, CircleShape),
            contentAlignment = Alignment.Center
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Box(Modifier.size(6.dp).background(GOLD, CircleShape))
                Box(Modifier.size(6.dp).background(GOLD, CircleShape))
            }
        }
        Box(Modifier.size(8.dp).background(MORNING, CircleShape).align(Alignment.TopCenter))
        Box(Modifier.size(10.dp).background(CYAN, CircleShape).align(Alignment.BottomCenter))
    }
}

@Composable
fun TopBar(onAdmin: () -> Unit, isAdmin: Boolean, onAskGemini: () -> Unit) {
    Column(Modifier.fillMaxWidth().background(VOID).padding(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(42.dp).background(Brush.linearGradient(listOf(GOLD, MORNING)), CircleShape), contentAlignment = Alignment.Center) {
                Text("S", color = Color.Black, fontWeight = FontWeight.Black, fontSize = 22.sp)
            }
            Spacer(Modifier.width(8.dp))
            Column {
                Text("MorningStar", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 20.sp)
                Text("// LUCIFER EMBODIED • SOV-MS-001", color = CYAN, fontSize = 10.sp)
            }
            Spacer(Modifier.weight(1f))
            Button(onClick = onAdmin, colors = ButtonDefaults.buttonColors(containerColor = if (isAdmin) GOLD else PANEL2)) {
                Text(if (isAdmin) "ADMIN ON" else "ADMIN", color = if (isAdmin) Color.Black else Color.White, fontSize = 11.sp)
            }
            Spacer(Modifier.width(6.dp))
            MorningStarAvatar(42)
        }
        Row(
            Modifier.fillMaxWidth().padding(top = 10.dp).background(PANEL2, RoundedCornerShape(24.dp)).clickable { onAskGemini() }.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("✦  Ask any AI...  •  MorningStar", color = Color.White.copy(0.6f), fontSize = 13.sp)
            Spacer(Modifier.weight(1f))
            Box(Modifier.size(28.dp).background(GEMINI_GRAD, CircleShape), contentAlignment = Alignment.Center) { Text("✦", color = Color.White) }
        }
    }
}

@Composable
fun IdentityPanel() {
    Column(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp)
            .background(PANEL, RoundedCornerShape(14.dp))
            .border(1.dp, GOLD.copy(alpha = 0.55f), RoundedCornerShape(14.dp))
            .padding(12.dp)
    ) {
        Text("surdemise@morningstar:~$ whoami", color = MORNING, fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace, fontSize = 12.sp)
        Spacer(Modifier.height(5.dp))
        Text("Michael Sandford · SurDemise · Lucifer embodied", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
        Text("MorningStar // light-bringer", color = GOLD, fontSize = 11.sp)
    }
}

@Composable
fun StoryRow() {
    val stories = listOf("MorningStar" to "LIVE", "Dragon" to "NEW", "Forge" to "HOT", "Vault" to "SECURE", "You" to "+")
    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(10.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        stories.forEach { (name, tag) ->
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Box(Modifier.size(72.dp).background(PANEL, CircleShape).border(2.dp, if (tag == "LIVE") Color.Red else GOLD, CircleShape).padding(3.dp)) {
                    MorningStarAvatar(60)
                }
                Text(name, color = Color.White, fontSize = 11.sp)
                Text(tag, color = if (tag == "LIVE") Color.Red else CYAN, fontSize = 9.sp)
            }
        }
    }
}

@Composable
fun Composer(onPost: (String) -> Unit) {
    var t by remember { mutableStateOf("") }
    Row(Modifier.fillMaxWidth().background(PANEL).padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
        MorningStarAvatar(40)
        TextField(
            value = t,
            onValueChange = { t = it },
            placeholder = { Text("Transmit, SurDemise...") },
            modifier = Modifier.weight(1f).padding(horizontal = 8.dp),
            colors = TextFieldDefaults.colors(unfocusedContainerColor = PANEL2, focusedContainerColor = PANEL2, unfocusedIndicatorColor = Color.Transparent, focusedIndicatorColor = Color.Transparent),
            shape = RoundedCornerShape(24.dp)
        )
        Button(onClick = { if (t.isNotBlank()) { onPost(t.trim()); t = "" } }, colors = ButtonDefaults.buttonColors(containerColor = GOLD)) {
            Text("Post", color = Color.Black)
        }
    }
}

@Composable
fun FeedCard(post: PostItem, isAdmin: Boolean, onLike: () -> Unit, onDelete: () -> Unit) {
    Column(Modifier.fillMaxWidth().background(PANEL).padding(14.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            MorningStarAvatar(40)
            Column(Modifier.padding(start = 8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(post.author, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    if (post.isGemini) {
                        Spacer(Modifier.width(6.dp))
                        Box(Modifier.background(GEMINI_GRAD, RoundedCornerShape(8.dp)).padding(horizontal = 6.dp, vertical = 2.dp)) {
                            Text("✦ AI", color = Color.White, fontSize = 9.sp)
                        }
                    }
                }
                Text("Just now • SOV-MS-001 • 🌐", color = Color.White.copy(0.5f), fontSize = 11.sp)
            }
            Spacer(Modifier.weight(1f))
            if (isAdmin) {
                Button(onClick = onDelete, colors = ButtonDefaults.buttonColors(containerColor = CRIMSON.copy(alpha = 0.2f)), contentPadding = PaddingValues(horizontal = 10.dp, vertical = 4.dp)) {
                    Text("DEL", color = CRIMSON, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
            } else {
                Text("•••", color = Color.White)
            }
        }
        Spacer(Modifier.height(8.dp))
        Text(post.body, color = Color.White, fontSize = 14.sp)
        Box(
            Modifier.fillMaxWidth().height(160.dp).padding(top = 10.dp)
                .background(Brush.linearGradient(listOf(Color(0xFF0A0A23), Color(0xFF1A1A2E))), RoundedCornerShape(16.dp))
                .border(1.dp, GOLD.copy(0.4f), RoundedCornerShape(16.dp)),
            contentAlignment = Alignment.Center
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text("◉ MORNINGSTAR", color = MORNING, fontWeight = FontWeight.Bold)
                Text("Intent = 1 • Thought = 1 • Action = 1", color = CYAN, fontSize = 11.sp)
                Text("Reality = 1 • Ledger = 1 • Memory = 1", color = CYAN, fontSize = 11.sp)
                Spacer(Modifier.height(8.dp))
                Box(Modifier.size(36.dp).background(CYAN, CircleShape))
            }
        }
        Row(Modifier.fillMaxWidth().padding(top = 12.dp), horizontalArrangement = Arrangement.SpaceEvenly) {
            Text("👍 ${post.likes}  Like", color = Color.White.copy(0.8f), fontSize = 13.sp, modifier = Modifier.clickable { onLike() }.padding(4.dp))
            Text("💬 Comment", color = Color.White.copy(0.7f), fontSize = 13.sp, modifier = Modifier.padding(4.dp))
            Text("↗ Share", color = Color.White.copy(0.7f), fontSize = 13.sp, modifier = Modifier.padding(4.dp))
        }
    }
    Spacer(Modifier.height(8.dp))
}

@Composable
fun UniversalAiWorkspace(onClose: () -> Unit) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val scope = rememberCoroutineScope()
    var provider by remember { mutableStateOf(AiGateway.providers.first()) }
    var providerMenu by remember { mutableStateOf(false) }
    var model by remember { mutableStateOf(provider.model) }
    var endpoint by remember { mutableStateOf(provider.endpoint) }
    var apiKey by remember { mutableStateOf("") }
    var saveKey by remember { mutableStateOf(false) }
    var prompt by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    val messages = remember { mutableStateListOf<AiMessage>() }

    LaunchedEffect(provider.id) {
        val profile = AiGateway.loadProfile(context, provider)
        model = profile.first
        endpoint = profile.second
        apiKey = AiGateway.loadKey(context, provider.id)
        saveKey = apiKey.isNotBlank()
        messages.clear()
        messages.addAll(AiGateway.loadConversation(context, provider.id))
        error = ""
    }

    Column(Modifier.fillMaxWidth().height(620.dp).background(PANEL2).padding(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(34.dp).background(GEMINI_GRAD, CircleShape), contentAlignment = Alignment.Center) { Text("✦", color = Color.White) }
            Column(Modifier.padding(start = 8.dp)) {
                Text("MorningStar · Universal AI", color = Color.White, fontWeight = FontWeight.Bold)
                Text("One interface · Local-first · Provider-neutral", color = CYAN, fontSize = 10.sp)
            }
            Spacer(Modifier.weight(1f))
            TextButton(onClick = onClose) { Text("CLOSE") }
        }
        Spacer(Modifier.height(8.dp))
        Box {
            OutlinedButton(onClick = { providerMenu = true }, modifier = Modifier.fillMaxWidth()) {
                Text("PROVIDER  ·  ${provider.label}", color = Color.White)
            }
            DropdownMenu(expanded = providerMenu, onDismissRequest = { providerMenu = false }) {
                AiGateway.providers.forEach { option ->
                    DropdownMenuItem(text = { Text(option.label) }, onClick = {
                        provider = option
                        providerMenu = false
                    })
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            TextField(model, { model = it }, label = { Text("Model") }, modifier = Modifier.weight(1f), singleLine = true)
            TextButton(onClick = {
                messages.clear()
                AiGateway.clearConversation(context, provider.id)
                error = ""
            }) { Text("NEW CHAT") }
        }
        TextField(endpoint, { endpoint = it }, label = { Text("Endpoint") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        TextField(
            value = apiKey,
            onValueChange = { apiKey = it },
            label = { Text(if (provider.kind == "ollama" || provider.id == "llamacpp") "API key (optional)" else "API key") },
            placeholder = { Text("Credential stays on this device") },
            modifier = Modifier.fillMaxWidth(),
            visualTransformation = PasswordVisualTransformation(),
            singleLine = true
        )
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = saveKey, onCheckedChange = { saveKey = it })
            Text("Store credential encrypted with Android Keystore", color = Color.White, fontSize = 11.sp, modifier = Modifier.weight(1f))
            TextButton(onClick = {
                if (saveKey && apiKey.isNotBlank()) AiGateway.saveKey(context, provider.id, apiKey)
                else if (!saveKey) AiGateway.saveKey(context, provider.id, "")
                error = if (saveKey && apiKey.isNotBlank()) "Encrypted credential saved on device." else "Credential storage preference updated."
            }) { Text("SAVE") }
        }
        Divider(color = Color.White.copy(alpha = 0.12f))
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(vertical = 8.dp)) {
            if (messages.isEmpty()) {
                Text("Select a provider and model. Local endpoints work without a cloud credential. External providers require your own API key.", color = Color.White.copy(alpha = 0.65f), fontSize = 13.sp)
                Text("AI output is advisory. It cannot authorize system actions.", color = MORNING, fontSize = 11.sp, modifier = Modifier.padding(top = 8.dp))
            }
            messages.filter { it.role != "system" }.forEach { message ->
                Column(Modifier.fillMaxWidth().padding(vertical = 4.dp)
                    .background(if (message.role == "user") PANEL else VOID, RoundedCornerShape(12.dp)).padding(10.dp)) {
                    Text(if (message.role == "user") "YOU" else "ASSISTANT", color = CYAN, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    Text(message.content, color = Color.White, fontSize = 13.sp)
                }
            }
        }
        if (error.isNotBlank()) Text(error, color = if (error.startsWith("Encrypted")) CYAN else MORNING, fontSize = 11.sp)
        Row(verticalAlignment = Alignment.CenterVertically) {
            TextField(
                value = prompt,
                onValueChange = { prompt = it },
                placeholder = { Text("Message any connected AI…") },
                modifier = Modifier.weight(1f),
                maxLines = 4
            )
            Spacer(Modifier.width(6.dp))
            Button(enabled = !busy && prompt.isNotBlank(), onClick = {
                val question = prompt.trim()
                prompt = ""
                AiGateway.saveProfile(context, provider.id, model.trim(), endpoint.trim())
                messages.add(AiMessage("user", question))
                if (messages.none { it.role == "system" }) messages.add(0, AiMessage("system", "You are an assistant inside ArcaneXus MorningStar. Be accurate, state uncertainty, and never claim to have executed actions."))
                AiGateway.saveConversation(context, provider.id, messages.toList())
                busy = true
                error = ""
                scope.launch {
                    try {
                        val answer = AiGateway.ask(context, provider, model.trim(), endpoint.trim(), apiKey.trim(), messages.toList())
                        messages.add(AiMessage("assistant", answer))
                        AiGateway.saveConversation(context, provider.id, messages.toList())
                        TriggerAudit.record(context, "AI_GATEWAY", "RESPONSE", "Provider response received", details = mapOf("provider" to provider.id, "model" to model))
                    } catch (e: Exception) {
                        error = e.message ?: "Provider request failed."
                        TriggerAudit.record(context, "AI_GATEWAY", "ERROR", error, decision = "NO_ACTION")
                    } finally {
                        busy = false
                    }
                }
            }) { Text(if (busy) "…" else "SEND") }
        }
    }
}

@Composable
fun AdminPanel(
    users: List<UserNode>,
    postCount: Int,
    onKick: (String) -> Unit,
    onBan: (String) -> Unit,
    onRestore: (String) -> Unit,
    onAddUser: (String) -> Unit,
    onWipeLedger: () -> Unit
) {
    var god by remember { mutableStateOf(true) }
    var omni by remember { mutableStateOf(true) }
    var audit by remember { mutableStateOf(true) }
    var newHandle by remember { mutableStateOf("") }

    Column(Modifier.fillMaxWidth().background(Color(0xFF1A0A0A)).padding(16.dp)) {
        Text("⚙️ DEVELOPER ADMIN • SOV-MS-001", color = GOLD, fontWeight = FontWeight.Bold)
        Text("Operator: Michael Sandford • SurDemise • Lucifer embodied • Root: 1121", color = Color.White, fontSize = 12.sp)
        Row(Modifier.padding(top = 10.dp), verticalAlignment = Alignment.CenterVertically) { Text("God Conscious", color = Color.White, modifier = Modifier.weight(1f)); Switch(god, { god = it }) }
        Row(verticalAlignment = Alignment.CenterVertically) { Text("Omniscoped", color = Color.White, modifier = Modifier.weight(1f)); Switch(omni, { omni = it }) }
        Row(verticalAlignment = Alignment.CenterVertically) { Text("Audit / Ledger", color = Color.White, modifier = Modifier.weight(1f)); Switch(audit, { audit = it }) }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(top = 8.dp)) {
            Button(onClick = {}) { Text("EXECUTE", fontSize = 11.sp) }
            Button(onClick = onWipeLedger, colors = ButtonDefaults.buttonColors(containerColor = CRIMSON)) { Text("WIPE POSTS", fontSize = 11.sp, color = Color.White) }
        }
        Spacer(Modifier.height(14.dp))
        Text("👥 USER MANAGER (${users.count { it.status == "ACTIVE" }}/${users.size} ACTIVE)", color = MORNING, fontWeight = FontWeight.Bold, fontSize = 13.sp)
        Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            TextField(value = newHandle, onValueChange = { newHandle = it }, placeholder = { Text("Add node handle...") }, modifier = Modifier.weight(1f), singleLine = true)
            Spacer(Modifier.width(8.dp))
            Button(onClick = { if (newHandle.isNotBlank()) { onAddUser(newHandle.trim()); newHandle = "" } }, colors = ButtonDefaults.buttonColors(containerColor = GOLD)) {
                Text("+", color = Color.Black, fontWeight = FontWeight.Bold)
            }
        }
        users.forEach { u ->
            val statusColor = when (u.status) { "ACTIVE" -> CYAN; "KICKED" -> MORNING; else -> CRIMSON }
            Row(Modifier.fillMaxWidth().padding(vertical = 4.dp).background(PANEL, RoundedCornerShape(10.dp)).padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("${u.handle} • ${u.role}", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    Text("STATUS: ${u.status}", color = statusColor, fontSize = 10.sp)
                }
                if (u.role != "ROOT") {
                    if (u.status == "ACTIVE") {
                        Button(onClick = { onKick(u.handle) }, colors = ButtonDefaults.buttonColors(containerColor = PANEL2), contentPadding = PaddingValues(horizontal = 8.dp, vertical = 4.dp)) { Text("KICK", color = MORNING, fontSize = 10.sp) }
                        Spacer(Modifier.width(4.dp))
                        Button(onClick = { onBan(u.handle) }, colors = ButtonDefaults.buttonColors(containerColor = CRIMSON.copy(alpha = 0.25f)), contentPadding = PaddingValues(horizontal = 8.dp, vertical = 4.dp)) { Text("BAN", color = CRIMSON, fontSize = 10.sp) }
                    } else {
                        Button(onClick = { onRestore(u.handle) }, colors = ButtonDefaults.buttonColors(containerColor = CYAN.copy(alpha = 0.2f)), contentPadding = PaddingValues(horizontal = 8.dp, vertical = 4.dp)) { Text("RESTORE", color = CYAN, fontSize = 10.sp) }
                    }
                }
            }
        }
        Text("Users: ${users.size} • Posts: $postCount • Vault: SIGNED • Status: ONLINE", color = CYAN, fontSize = 11.sp, modifier = Modifier.padding(top = 8.dp))
    }
}

@Composable
fun DevAdminApp() {
    var isAdmin by remember { mutableStateOf(false) }
    var showGemini by remember { mutableStateOf(false) }
    var nextId by remember { mutableStateOf(10) }
    val posts = remember {
        mutableStateListOf(
            PostItem(1, "MorningStar", "The light-bringer does not guess. It illuminates. MorningStar online.", 1121, true),
            PostItem(2, "MorningStar", "Forge v2 is ready. Python + Swift + Kotlin in one tap.", 777, true),
            PostItem(3, "SurDemise", "Michael Sandford · SurDemise · Lucifer embodied. Operator identity loaded.", 1121, false)
        )
    }
    val users = remember {
        mutableStateListOf(
            UserNode("SurDemise · Michael Sandford", "ROOT", "ACTIVE"),
            UserNode("MorningStar", "AI-CORE", "ACTIVE"),
            UserNode("GuestNode-01", "NODE", "ACTIVE")
        )
    }
    var tab by remember { mutableStateOf(0) }

    Scaffold(bottomBar = {
        NavigationBar(containerColor = PANEL) {
            listOf("Feed" to "🏠", "Watch" to "▶️", "AI Hub" to "✦", "Vault" to "🔒", "Menu" to "☰").forEachIndexed { i, (l, icon) ->
                NavigationBarItem(selected = tab == i, onClick = { tab = i; if (i == 2) showGemini = !showGemini }, icon = { Text(icon) }, label = { Text(l) })
            }
        }
    }) { pad ->
        LazyColumn(Modifier.padding(pad).fillMaxSize().background(VOID)) {
            item {
                TopBar(onAdmin = { isAdmin = !isAdmin }, isAdmin = isAdmin, onAskGemini = { showGemini = true })
                IdentityPanel()
                StoryRow()
                Composer { text -> posts.add(0, PostItem(nextId++, "SurDemise", text, 1, false)) }
            }
            if (isAdmin) {
                item {
                    AdminPanel(
                        users = users,
                        postCount = posts.size,
                        onKick = { h -> val i = users.indexOfFirst { it.handle == h }; if (i >= 0) users[i] = users[i].copy(status = "KICKED") },
                        onBan = { h -> val i = users.indexOfFirst { it.handle == h }; if (i >= 0) users[i] = users[i].copy(status = "BANNED"); posts.removeAll { it.author == h } },
                        onRestore = { h -> val i = users.indexOfFirst { it.handle == h }; if (i >= 0) users[i] = users[i].copy(status = "ACTIVE") },
                        onAddUser = { h -> if (users.none { it.handle.equals(h, ignoreCase = true) }) users.add(UserNode(h, "NODE", "ACTIVE")) },
                        onWipeLedger = { posts.clear() }
                    )
                }
            }
            if (showGemini) { item { UniversalAiWorkspace { showGemini = false } } }
            items(posts, key = { it.id }) { p ->
                FeedCard(
                    post = p,
                    isAdmin = isAdmin,
                    onLike = { val i = posts.indexOfFirst { it.id == p.id }; if (i >= 0) posts[i] = posts[i].copy(likes = posts[i].likes + 1) },
                    onDelete = { posts.removeAll { it.id == p.id } }
                )
            }
            item {
                Spacer(Modifier.height(20.dp))
                Text("morningstar // lucifer embodied • SOV-MS-001 • OMNISCOPED • 1121 ROOT • 00777", color = Color.White.copy(0.4f), fontSize = 10.sp, modifier = Modifier.padding(16.dp))
            }
        }
    }
}
