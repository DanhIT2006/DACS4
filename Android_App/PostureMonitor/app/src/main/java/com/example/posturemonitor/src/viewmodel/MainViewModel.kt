package com.example.posturemonitor

import android.app.Application
import android.content.Context
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.Gson
import io.socket.client.IO
import io.socket.client.Socket
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class UiState(
    val serverUrl: String,
    val userId: String,
    val range: String = "week",
    val stats: StatsResponse? = null,
    val history: List<EventItem> = emptyList(),
    val lastEvent: EventItem? = null,
    val loading: Boolean = false,
    val connected: Boolean = false,
    val error: String? = null,
)

class MainViewModel(app: Application) : AndroidViewModel(app) {

    companion object {
        // 10.0.2.2 = máy tính chủ nhìn từ Android Emulator. Điện thoại thật: đổi trong tab Cài đặt.
        const val DEFAULT_URL = "http://10.0.2.2:3000"
        const val DEFAULT_USER = "danh01"
    }

    private val prefs = app.getSharedPreferences("settings", Context.MODE_PRIVATE)
    private val gson = Gson()

    private val _state = MutableStateFlow(
        UiState(
            serverUrl = prefs.getString("url", DEFAULT_URL) ?: DEFAULT_URL,
            userId = prefs.getString("userId", DEFAULT_USER) ?: DEFAULT_USER,
        )
    )
    val state: StateFlow<UiState> = _state.asStateFlow()

    private var api: ApiService = ApiClient.create(_state.value.serverUrl)
    private var socket: Socket? = null

    init {
        connectSocket()
        refresh()
    }

    private fun normalize(url: String): String {
        var u = url.trim().trimEnd('/')
        if (!u.startsWith("http://") && !u.startsWith("https://")) u = "http://$u"
        return u
    }

    /** Tải lại thống kê + lịch sử từ server. */
    fun refresh() {
        val s = _state.value
        val currentApi = api
        viewModelScope.launch {
            _state.update { it.copy(loading = true, error = null) }
            try {
                val stats = currentApi.stats(s.userId, s.range)
                val hist = currentApi.history(s.userId, 1, 50)
                _state.update { it.copy(stats = stats, history = hist.items, loading = false) }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = "Không kết nối được server: ${e.message}")
                }
            }
        }
    }

    fun setRange(range: String) {
        _state.update { it.copy(range = range) }
        refresh()
    }

    fun saveSettings(url: String, userId: String) {
        val u = normalize(url)
        val id = userId.trim().ifEmpty { DEFAULT_USER }
        try {
            api = ApiClient.create(u)
        } catch (e: Exception) {
            _state.update { it.copy(error = "Địa chỉ server không hợp lệ") }
            return
        }
        prefs.edit().putString("url", u).putString("userId", id).apply()
        _state.update {
            it.copy(serverUrl = u, userId = id, stats = null, history = emptyList(), lastEvent = null)
        }
        connectSocket()
        refresh()
    }

    fun testConnection(url: String, onResult: (String) -> Unit) {
        viewModelScope.launch {
            val msg = try {
                val h = ApiClient.create(normalize(url)).health()
                if (h.ok && h.db) "✅ Kết nối thành công" else "⚠️ Server chạy nhưng database chưa sẵn sàng"
            } catch (e: Exception) {
                "❌ Không kết nối được: ${e.message}"
            }
            onResult(msg)
        }
    }

    // ---------- Realtime (Socket.IO) ----------

    private fun connectSocket() {
        socket?.disconnect()
        socket?.off()
        try {
            val s = IO.socket(normalize(_state.value.serverUrl))
            s.on(Socket.EVENT_CONNECT) { _ -> _state.update { it.copy(connected = true) } }
            s.on(Socket.EVENT_DISCONNECT) { _ -> _state.update { it.copy(connected = false) } }
            s.on(Socket.EVENT_CONNECT_ERROR) { _ -> _state.update { it.copy(connected = false) } }
            s.on("posture:event") { args -> onSocketEvent(args) }
            s.connect()
            socket = s
        } catch (e: Exception) {
            socket = null
            _state.update { it.copy(connected = false) }
        }
    }

    private fun onSocketEvent(args: Array<out Any?>) {
        val json = args.firstOrNull()?.toString() ?: return
        val ev = try {
            gson.fromJson(json, EventItem::class.java)
        } catch (e: Exception) {
            return
        }
        if (ev.userId != _state.value.userId) return

        _state.update {
            it.copy(
                lastEvent = ev,
                history = listOf(ev) + it.history.filter { h -> h.id != ev.id },
            )
        }
        // Cập nhật lại biểu đồ cho khớp số liệu mới
        val s = _state.value
        val currentApi = api
        viewModelScope.launch {
            try {
                val stats = currentApi.stats(s.userId, s.range)
                _state.update { it.copy(stats = stats) }
            } catch (_: Exception) {
            }
        }
    }

    override fun onCleared() {
        socket?.disconnect()
        socket?.off()
        super.onCleared()
    }
}
