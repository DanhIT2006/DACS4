package com.example.posturemonitor.src.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.posturemonitor.RetrofitClient
import com.example.posturemonitor.src.data.model.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class UiState(
    val live: LiveState = LiveState(),
    val config: SystemConfig = SystemConfig(),
    val events: List<PostureEvent> = emptyList(),
    val postureScore: Int = 100,
    val errorBreakdown: Map<String, Int> = emptyMap(),
    val statusMessage: String? = null,
    val isConnected: Boolean = false
)

class MainViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(UiState())
    val uiState: StateFlow<UiState> = _uiState.asStateFlow()

    private val api = RetrofitClient.api

    init {
        startLivePolling()
        refreshEvents()
    }

    private fun startLivePolling() {
        viewModelScope.launch {
            while (true) {
                try {
                    val res = api.getLiveState()
                    _uiState.value = _uiState.value.copy(
                        live = res.live,
                        config = res.config,
                        isConnected = true
                    )
                } catch (e: Exception) {
                    _uiState.value = _uiState.value.copy(isConnected = false)
                }
                delay(1500)
            }
        }
    }

    fun refreshEvents() {
        viewModelScope.launch {
            try {
                val list = api.getEvents()
                val badEvents = list.filter { it.postureType != "GOOD" }

                // Tính điểm tư thế (mỗi lỗi nhẹ -2đ, trung bình -4đ, nặng -6đ, tối thiểu 0đ)
                val penalty = badEvents.sumOf { (it.severity.coerceIn(1, 3)) * 2 }
                val score = (100 - penalty).coerceIn(0, 100)

                val breakdown = badEvents.groupingBy { it.postureType }.eachCount()

                _uiState.value = _uiState.value.copy(
                    events = list,
                    postureScore = score,
                    errorBreakdown = breakdown
                )
            } catch (_: Exception) {
            }
        }
    }

    fun updateConfig(minDist: Int, delaySec: Int, sedentaryMin: Int, isMuted: Boolean) {
        viewModelScope.launch {
            try {
                api.updateConfig(ConfigUpdateRequest(minDist, delaySec, sedentaryMin, isMuted))
                _uiState.value = _uiState.value.copy(
                    config = SystemConfig(minDist, delaySec, sedentaryMin, isMuted),
                    statusMessage = "Đã lưu cấu hình lên hệ thống"
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(statusMessage = "Lỗi kết nối Server")
            }
        }
    }

    fun triggerCalibrate() {
        viewModelScope.launch {
            try {
                api.requestCalibrate()
                _uiState.value = _uiState.value.copy(
                    statusMessage = "Đã gửi lệnh hiệu chuẩn! Hãy ngồi thẳng trước camera."
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(statusMessage = "Không gửi được lệnh hiệu chuẩn")
            }
        }
    }

    fun clearMessage() {
        _uiState.value = _uiState.value.copy(statusMessage = null)
    }
}