package com.sopno.ai

import android.content.Intent
import android.os.Bundle
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.Locale

private val Night = Color(0xFF080D18)
private val SurfaceDark = Color(0xFF121C2D)
private val Cyan = Color(0xFF35C9D0)
private val TextMain = Color(0xFFEAF2FF)
private val TextMuted = Color(0xFF91A3BA)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { SopnoRoot() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SopnoRoot() {
    val context = LocalContext.current
    val store = remember { SopnoStore(context) }
    val prefs = remember { context.getSharedPreferences("sopno_settings", 0) }
    var backendUrl by remember { mutableStateOf(prefs.getString("backend", "http://127.0.0.1:8000") ?: "http://127.0.0.1:8000") }
    var currentTab by remember { mutableStateOf("Chat") }
    val messages = remember { mutableStateListOf<Pair<String, String>>().apply { addAll(store.messages()) } }
    val notes = remember { mutableStateListOf<Note>().apply { addAll(store.notes()) } }
    val tasks = remember { mutableStateListOf<TaskItem>().apply { addAll(store.tasks()) } }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("Local assistant ready") }
    val scope = rememberCoroutineScope()
    var tts by remember { mutableStateOf<TextToSpeech?>(null) }

    DisposableEffect(Unit) {
        val engine = TextToSpeech(context) { }
        tts = engine
        onDispose { engine.stop(); engine.shutdown() }
    }

    val voiceLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val spoken = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (!spoken.isNullOrBlank()) {
            messages.add("user" to spoken)
            store.saveMessage("user", spoken)
            busy = true
            scope.launch {
                try {
                    val reply = withContext(Dispatchers.IO) { SopnoApi.chat(backendUrl, spoken) }
                    messages.add("assistant" to reply)
                    store.saveMessage("assistant", reply)
                    tts?.speak(reply, TextToSpeech.QUEUE_FLUSH, null, "sopno-reply")
                    status = "Connected"
                } catch (e: Exception) {
                    status = e.message ?: "Connection failed"
                } finally { busy = false }
            }
        }
    }

    MaterialTheme(colorScheme = darkColorScheme(
        primary = Cyan,
        background = Night,
        surface = SurfaceDark,
        onBackground = TextMain,
        onSurface = TextMain
    )) {
        Scaffold(
            containerColor = Night,
            topBar = {
                TopAppBar(
                    title = {
                        Column {
                            Text("SOPNO AI", color = TextMain, fontWeight = FontWeight.Bold)
                            Text(status, color = TextMuted, fontSize = 11.sp, maxLines = 1)
                        }
                    },
                    actions = {
                        Icon(Icons.Default.AutoAwesome, contentDescription = "Sopno", tint = Cyan, modifier = Modifier.padding(end = 18.dp))
                    },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = Night)
                )
            },
            bottomBar = {
                NavigationBar(containerColor = SurfaceDark) {
                    val tabs = listOf("Chat", "Skills", "Memory", "Tasks", "Improve", "Settings")
                    val icons = listOf(Icons.Default.Chat, Icons.Default.Extension, Icons.Default.Memory,
                        Icons.Default.CheckCircle, Icons.Default.Build, Icons.Default.Settings)
                    tabs.forEachIndexed { index, tab ->
                        NavigationBarItem(
                            selected = currentTab == tab,
                            onClick = { currentTab = tab },
                            icon = { Icon(icons[index], contentDescription = tab) },
                            label = { Text(tab, fontSize = 9.sp) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = Cyan,
                                selectedTextColor = Cyan,
                                indicatorColor = Color(0xFF20394A),
                                unselectedIconColor = TextMuted,
                                unselectedTextColor = TextMuted
                            )
                        )
                    }
                }
            }
        ) { padding ->
            Box(Modifier.fillMaxSize().padding(padding)) {
                when (currentTab) {
                    "Chat" -> ChatPage(
                        messages = messages,
                        busy = busy,
                        onSend = { text ->
                            if (text.isNotBlank() && !busy) {
                                messages.add("user" to text)
                                store.saveMessage("user", text)
                                busy = true
                                scope.launch {
                                    try {
                                        val answer = withContext(Dispatchers.IO) { SopnoApi.chat(backendUrl, text) }
                                        messages.add("assistant" to answer)
                                        store.saveMessage("assistant", answer)
                                        status = "Connected • local model"
                                    } catch (e: Exception) {
                                        val error = "SOPNO connection error: ${e.message ?: "Unknown error"}. Check that the FastAPI server and local model are running."
                                        messages.add("assistant" to error)
                                        store.saveMessage("assistant", error)
                                        status = "Backend unavailable"
                                    } finally { busy = false }
                                }
                            }
                        },
                        onVoice = {
                            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                                putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
                                putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to SOPNO")
                            }
                            try { voiceLauncher.launch(intent) } catch (_: Exception) { status = "No speech recognition app found" }
                        }
                    )
                    "Skills" -> SkillsPage(prefs)
                    "Memory" -> MemoryPage(notes, onAdd = { value ->
                        store.addNote(value); notes.clear(); notes.addAll(store.notes())
                    }, onDelete = { id ->
                        store.deleteNote(id); notes.clear(); notes.addAll(store.notes())
                    })
                    "Tasks" -> TasksPage(tasks,
                        onAdd = { value -> store.addTask(value); tasks.clear(); tasks.addAll(store.tasks()) },
                        onToggle = { item -> store.setTaskDone(item.id, !item.done); tasks.clear(); tasks.addAll(store.tasks()) },
                        onDelete = { id -> store.deleteTask(id); tasks.clear(); tasks.addAll(store.tasks()) }
                    )
                    "Improve" -> ImprovePage()
                    "Settings" -> SettingsPage(
                        backendUrl = backendUrl,
                        onBackendChange = { backendUrl = it; prefs.edit().putString("backend", it).apply() }
                    )
                }
            }
        }
    }
}

@Composable
private fun PageHeader(title: String, subtitle: String) {
    Column(Modifier.padding(start = 18.dp, end = 18.dp, top = 18.dp, bottom = 10.dp)) {
        Text(title, color = TextMain, fontSize = 23.sp, fontWeight = FontWeight.Bold)
        Text(subtitle, color = TextMuted, fontSize = 13.sp)
    }
}

@Composable
private fun DarkCard(content: @Composable ColumnScope.() -> Unit) {
    Card(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = SurfaceDark)
    ) { Column(Modifier.padding(14.dp), content = content) }
}

@Composable
private fun ChatPage(
    messages: List<Pair<String, String>>,
    busy: Boolean,
    onSend: (String) -> Unit,
    onVoice: () -> Unit
) {
    var draft by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize()) {
        PageHeader("Command Center", "Your personal AI • English + বাংলা")
        LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(bottom = 12.dp)) {
            if (messages.isEmpty()) {
                item {
                    DarkCard {
                        Text("Hello! I'm SOPNO. Ask me a question or use the microphone to speak.", color = TextMain)
                    }
                }
            }
            items(messages) { (role, content) ->
                DarkCard {
                    Text(if (role == "user") "YOU" else "SOPNO", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(4.dp))
                    Text(content, color = TextMain)
                }
            }
            if (busy) item { DarkCard { CircularProgressIndicator(color = Cyan, modifier = Modifier.size(22.dp)) } }
        }
        Row(
            Modifier.fillMaxWidth().padding(10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            OutlinedTextField(
                value = draft,
                onValueChange = { draft = it },
                modifier = Modifier.weight(1f),
                placeholder = { Text("Message SOPNO…") },
                maxLines = 4,
                shape = RoundedCornerShape(14.dp)
            )
            IconButton(onClick = onVoice, enabled = !busy) {
                Icon(Icons.Default.Mic, contentDescription = "Voice input", tint = Cyan)
            }
            IconButton(onClick = { val value = draft.trim(); if (value.isNotEmpty()) { onSend(value); draft = "" } }, enabled = !busy && draft.isNotBlank()) {
                Icon(Icons.Default.Send, contentDescription = "Send", tint = Cyan)
            }
        }
    }
}

@Composable
private fun SkillsPage(prefs: android.content.SharedPreferences) {
    val skills = listOf(
        "Web research" to "Search and summarize public information",
        "Programming" to "Kotlin, Python, APIs and debugging",
        "Android diagnostics" to "Device status and supported settings",
        "File helper" to "Organize files the user selects",
        "Task planning" to "Break goals into actionable steps",
        "Cybersecurity lab" to "Defensive, authorized security learning",
        "Voice assistant" to "Speech input and spoken replies"
    )
    var refresh by remember { mutableIntStateOf(0) }
    Column {
        PageHeader("Skills", "Enable or disable assistant capabilities")
        LazyColumn {
            items(skills) { (name, description) ->
                key(refresh, name) {
                    var enabled by remember { mutableStateOf(prefs.getBoolean("skill_$name", true)) }
                    DarkCard {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(name, color = TextMain, fontWeight = FontWeight.SemiBold)
                                Text(description, color = TextMuted, fontSize = 12.sp)
                            }
                            Switch(checked = enabled, onCheckedChange = {
                                enabled = it
                                prefs.edit().putBoolean("skill_$name", it).apply()
                            })
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MemoryPage(notes: List<Note>, onAdd: (String) -> Unit, onDelete: (Long) -> Unit) {
    var draft by remember { mutableStateOf("") }
    Column {
        PageHeader("Memory", "Private notes stored on this phone")
        Row(Modifier.padding(horizontal = 14.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(draft, { draft = it }, Modifier.weight(1f), placeholder = { Text("Save a note or preference") })
            IconButton(onClick = { val value = draft.trim(); if (value.isNotEmpty()) { onAdd(value); draft = "" } }) {
                Icon(Icons.Default.Add, contentDescription = "Save note", tint = Cyan)
            }
        }
        LazyColumn {
            items(notes, key = { it.id }) { note ->
                DarkCard {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(note.content, Modifier.weight(1f), color = TextMain)
                        IconButton(onClick = { onDelete(note.id) }) {
                            Icon(Icons.Default.Delete, contentDescription = "Delete note", tint = Color(0xFFFF7777))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TasksPage(
    tasks: List<TaskItem>,
    onAdd: (String) -> Unit,
    onToggle: (TaskItem) -> Unit,
    onDelete: (Long) -> Unit
) {
    var draft by remember { mutableStateOf("") }
    Column {
        PageHeader("Tasks", "Create and track your personal tasks")
        Row(Modifier.padding(horizontal = 14.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(draft, { draft = it }, Modifier.weight(1f), placeholder = { Text("What needs to be done?") })
            IconButton(onClick = { val value = draft.trim(); if (value.isNotEmpty()) { onAdd(value); draft = "" } }) {
                Icon(Icons.Default.Add, contentDescription = "Add task", tint = Cyan)
            }
        }
        LazyColumn {
            items(tasks, key = { it.id }) { task ->
                DarkCard {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = task.done, onCheckedChange = { onToggle(task) })
                        Text(task.title, Modifier.weight(1f), color = if (task.done) TextMuted else TextMain)
                        IconButton(onClick = { onDelete(task.id) }) {
                            Icon(Icons.Default.Delete, contentDescription = "Delete task", tint = Color(0xFFFF7777))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ImprovePage() {
    Column {
        PageHeader("Self-improvement", "Owner-controlled project maintenance")
        DarkCard {
            Text("Code review workspace", color = Cyan, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Text("SOPNO can be extended to inspect source files, propose a patch, display a diff, create a backup and run checks before you approve the change.", color = TextMain)
        }
        DarkCard {
            Text("Approval required", color = Cyan, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Text("This release does not silently modify its own source or installed APK. Source changes must be reviewed and approved, then rebuilt and reinstalled as a signed app update.", color = TextMain)
        }
        DarkCard {
            Text("Protected operations", color = Cyan, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Text("No arbitrary shell execution, root escalation, hidden surveillance, private data extraction or bypass of Android permissions.", color = TextMain)
        }
    }
}

@Composable
private fun SettingsPage(backendUrl: String, onBackendChange: (String) -> Unit) {
    Column {
        PageHeader("Settings", "Connect SOPNO to your local AI engine")
        DarkCard {
            Text("FastAPI backend URL", color = TextMain, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(
                value = backendUrl,
                onValueChange = onBackendChange,
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                placeholder = { Text("http://127.0.0.1:8000") }
            )
            Spacer(Modifier.height(8.dp))
            Text("For the current Termux backend on this same phone, use http://127.0.0.1:8000.", color = TextMuted, fontSize = 12.sp)
        }
        DarkCard {
            Text("Device profile", color = TextMain, fontWeight = FontWeight.Bold)
            Text("OPPO F17 • Android 12 • 6 GB RAM", color = TextMuted)
            Text("Local-first inference • SQLite storage", color = TextMuted)
        }
    }
}
