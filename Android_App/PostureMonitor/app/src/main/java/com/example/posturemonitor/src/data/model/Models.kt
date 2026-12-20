package com.example.posturemonitor.src.data.model

data class SystemConfig(
    val minDistanceCm: Int = 45,
    val alertDelaySec: Int = 5,
    val sedentaryLimitMin: Int = 45,
    val isMuted: Boolean = false,
    val calibrateRequested: Boolean = false
)

data class LiveState(
    val postureType: String = "GOOD",
    val distanceCm: Double? = null,
    val isPresent: Boolean = false,
    val sittingMinutes: Int = 0,
    val lastUltrasonicAt: String? = null,
    val lastCameraAt: String? = null
)

data class LiveResponse(
    val live: LiveState = LiveState(),
    val config: SystemConfig = SystemConfig()
)

data class ConfigUpdateRequest(
    val minDistanceCm: Int,
    val alertDelaySec: Int,
    val sedentaryLimitMin: Int,
    val isMuted: Boolean
)

data class SimpleResponse(
    val ok: Boolean = false,
    val message: String? = null
)

data class PostureEvent(
    val _id: String? = null,
    val postureType: String = "GOOD",
    val source: String = "FUSION",
    val distanceCm: Double? = null,
    val durationSec: Int = 0,
    val severity: Int = 1,
    val timestamp: String? = null
)