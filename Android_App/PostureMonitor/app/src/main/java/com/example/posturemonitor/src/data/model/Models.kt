package com.example.posturemonitor

import com.google.gson.annotations.SerializedName

data class ByType(val distance: Int, val angle: Int, val both: Int)

data class Totals(val events: Int, val durationSec: Int, val alerts: Int, val byType: ByType)

data class Bucket(val bucket: String, val events: Int, val durationSec: Int, val alerts: Int)

data class StatsResponse(
    val userId: String,
    val range: String,
    val totals: Totals,
    val series: List<Bucket>,
)

data class EventItem(
    @SerializedName("_id") val id: String,
    val userId: String,
    val timestamp: String,
    val distanceCm: Double?,
    val angleDeg: Double?,
    val violationType: String,
    val durationSec: Int,
    val alerted: Boolean,
)

data class HistoryResponse(val page: Int, val limit: Int, val total: Int, val items: List<EventItem>)

data class HealthResponse(val ok: Boolean, val db: Boolean)
