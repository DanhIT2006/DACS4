package com.example.posturemonitor

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

@Composable
fun HistoryScreen(state: UiState) {
    if (state.history.isEmpty()) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Text(if (state.loading) "Đang tải..." else "Chưa có dữ liệu vi phạm")
        }
    } else {
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            item {
                Text(
                    "Lịch sử vi phạm (${state.history.size} gần nhất)",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
            }
            items(state.history, key = { it.id }) { ev -> HistoryRow(ev) }
        }
    }
}

@Composable
private fun HistoryRow(ev: EventItem) {
    Card(Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(typeEmoji(ev.violationType), style = MaterialTheme.typography.headlineSmall)
            Column(Modifier.weight(1f)) {
                Text(typeLabel(ev.violationType), fontWeight = FontWeight.Bold)
                Text(formatTime(ev.timestamp), style = MaterialTheme.typography.bodySmall)
            }
            Column(horizontalAlignment = Alignment.End) {
                val details = listOfNotNull(
                    ev.distanceCm?.let { "%.1f cm".format(it) },
                    ev.angleDeg?.let { "%.1f°".format(it) },
                ).joinToString(" · ")
                if (details.isNotEmpty()) Text(details, style = MaterialTheme.typography.bodySmall)
                Text(formatDuration(ev.durationSec), style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}
