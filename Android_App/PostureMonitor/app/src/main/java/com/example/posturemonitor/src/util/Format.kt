package com.example.posturemonitor

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

private fun parseIso(iso: String): Date? = try {
    SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", Locale.US)
        .apply { timeZone = TimeZone.getTimeZone("UTC") }
        .parse(iso)
} catch (e: Exception) {
    null
}

/** "2026-11-18T15:38:45.117Z" -> "18/11 22:38" (giờ của điện thoại) */
fun formatTime(iso: String): String {
    val d = parseIso(iso) ?: return iso
    return SimpleDateFormat("dd/MM HH:mm", Locale.getDefault()).format(d)
}

fun formatDuration(sec: Int): String = when {
    sec < 60 -> "${sec}s"
    sec < 3600 -> "${sec / 60} phút ${sec % 60}s"
    else -> "${sec / 3600} giờ ${(sec % 3600) / 60} phút"
}

fun typeLabel(type: String): String = when (type) {
    "distance" -> "Ngồi quá gần"
    "angle" -> "Sai tư thế"
    else -> "Quá gần + sai tư thế"
}

fun typeEmoji(type: String): String = when (type) {
    "distance" -> "📏"
    "angle" -> "🧍"
    else -> "⚠️"
}

/** Khoá bucket của server -> nhãn trục: "2026-11-18T09" -> "09h", "2026-11-18" -> "18/11" */
fun bucketLabel(key: String): String =
    if (key.length > 10) key.takeLast(2) + "h"
    else key.substring(8, 10) + "/" + key.substring(5, 7)
