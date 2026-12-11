package com.sopno.ai

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class Note(val id: Long, val content: String)
data class TaskItem(val id: Long, val title: String, val done: Boolean)

class SopnoStore(context: Context) : SQLiteOpenHelper(context, "sopno.db", null, 1) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE notes(id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL)")
        db.execSQL("CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)")
        db.execSQL("CREATE TABLE messages(id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) = Unit

    fun notes(): List<Note> = readableDatabase.rawQuery(
        "SELECT id, content FROM notes ORDER BY id DESC", null
    ).use { c ->
        buildList { while (c.moveToNext()) add(Note(c.getLong(0), c.getString(1))) }
    }

    fun addNote(value: String) {
        writableDatabase.execSQL("INSERT INTO notes(content) VALUES(?)", arrayOf(value))
    }

    fun deleteNote(id: Long) {
        writableDatabase.delete("notes", "id=?", arrayOf(id.toString()))
    }

    fun tasks(): List<TaskItem> = readableDatabase.rawQuery(
        "SELECT id, title, done FROM tasks ORDER BY id DESC", null
    ).use { c ->
        buildList { while (c.moveToNext()) add(TaskItem(c.getLong(0), c.getString(1), c.getInt(2) == 1)) }
    }

    fun addTask(value: String) {
        writableDatabase.execSQL("INSERT INTO tasks(title, done) VALUES(?, 0)", arrayOf(value))
    }

    fun setTaskDone(id: Long, done: Boolean) {
        writableDatabase.execSQL("UPDATE tasks SET done=? WHERE id=?", arrayOf(if (done) 1 else 0, id))
    }

    fun deleteTask(id: Long) {
        writableDatabase.delete("tasks", "id=?", arrayOf(id.toString()))
    }

    fun saveMessage(role: String, content: String) {
        writableDatabase.execSQL("INSERT INTO messages(role, content) VALUES(?, ?)", arrayOf(role, content))
    }

    fun messages(limit: Int = 50): List<Pair<String, String>> =
        readableDatabase.rawQuery(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
            arrayOf(limit.toString())
        ).use { c ->
            val rows = mutableListOf<Pair<String, String>>()
            while (c.moveToNext()) rows.add(c.getString(0) to c.getString(1))
            rows.reversed()
        }
}

object SopnoApi {
    fun chat(baseUrl: String, message: String): String {
        val cleanBase = baseUrl.trim().trimEnd('/')
        require(cleanBase.startsWith("http://127.0.0.1") ||
                cleanBase.startsWith("http://localhost") ||
                cleanBase.startsWith("https://")) {
            "Use localhost for the phone's local backend, or an HTTPS endpoint you trust."
        }
        val connection = (URL("$cleanBase/api/chat").openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 8000
            readTimeout = 240000
            doOutput = true
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
        }
        try {
            val payload = JSONObject().put("message", message).toString()
            connection.outputStream.use { it.write(payload.toByteArray(Charsets.UTF_8)) }
            val stream = if (connection.responseCode in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            val json = JSONObject(body)
            if (connection.responseCode !in 200..299) {
                throw IllegalStateException(json.optString("detail", "Backend error ${connection.responseCode}"))
            }
            return json.optString("reply", "The assistant returned an empty response.")
        } finally {
            connection.disconnect()
        }
    }
}
