package com.example.posturemonitor

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    state: UiState,
    onRangeChange: (String) -> Unit,
    onRefresh: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        // Tiêu đề + trạng thái kết nối realtime
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                "Giám sát tư thế",
                style = MaterialTheme.typography.headlineSmall,
                fontWeight = FontWeight.Bold,
            )
            Text(
                if (state.connected) "● Realtime" else "○ Offline",
                color = if (state.connected) Color(0xFF2E7D32) else Color.Gray,
                fontWeight = FontWeight.Medium,
            )
        }

        if (state.loading) LinearProgressIndicator(modifier = Modifier.fillMaxWidth())

        state.error?.let {
            Text(it, color = MaterialTheme.colorScheme.error)
        }

        // Vi phạm mới nhất (cập nhật realtime)
        val last = state.lastEvent
        if (last != null) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer),
            ) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Vi phạm mới nhất", style = MaterialTheme.typography.labelLarge)
                    Text(
                        "${typeEmoji(last.violationType)} ${typeLabel(last.violationType)}",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                    )
                    Text("${formatTime(last.timestamp)} · kéo dài ${formatDuration(last.durationSec)}")
                }
            }
        } else {
            Card(Modifier.fillMaxWidth()) {
                Text(
                    "Đang chờ dữ liệu từ thiết bị... Vi phạm mới sẽ hiện ngay tại đây.",
                    modifier = Modifier.padding(16.dp),
                    style = MaterialTheme.typography.bodyMedium,
                )
            }
        }

        // Chọn khoảng thời gian
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf("day" to "Ngày", "week" to "Tuần", "month" to "Tháng").forEach { (key, label) ->
                FilterChip(
                    selected = state.range == key,
                    onClick = { onRangeChange(key) },
                    label = { Text(label) },
                )
            }
        }

        state.stats?.let { s ->
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard("Số lần vi phạm", s.totals.events.toString(), Modifier.weight(1f))
                StatCard("Tổng thời gian", formatDuration(s.totals.durationSec), Modifier.weight(1f))
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard("Quá gần", s.totals.byType.distance.toString(), Modifier.weight(1f))
                StatCard("Sai tư thế", s.totals.byType.angle.toString(), Modifier.weight(1f))
                StatCard("Cả hai", s.totals.byType.both.toString(), Modifier.weight(1f))
            }
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(
                        if (s.range == "day") "Số lần vi phạm theo giờ (24 giờ qua)"
                        else "Số lần vi phạm theo ngày",
                        style = MaterialTheme.typography.titleSmall,
                        fontWeight = FontWeight.Bold,
                    )
                    BarChart(
                        values = s.series.map { it.events },
                        labels = s.series.map { bucketLabel(it.bucket) },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
        }

        Button(onClick = onRefresh, modifier = Modifier.fillMaxWidth()) {
            Text(if (state.error != null) "Thử lại" else "Làm mới")
        }
    }
}

@Composable
fun StatCard(title: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier) {
        Column(Modifier.padding(12.dp)) {
            Text(title, style = MaterialTheme.typography.labelMedium)
            Text(value, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        }
    }
}
