package com.example.posturemonitor.src.ui.history

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.posturemonitor.src.data.model.PostureEvent
import com.example.posturemonitor.src.viewmodel.MainViewModel

@Composable
fun HistoryScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("Lịch sử cảnh báo", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            TextButton(onClick = { viewModel.refreshEvents() }) {
                Text("Tải lại")
            }
        }

        Spacer(modifier = Modifier.height(8.dp))

        if (state.events.isEmpty()) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("Chưa có dữ liệu lịch sử.", color = Color.Gray)
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(state.events) { event ->
                    EventItemCard(event)
                }
            }
        }
    }
}

@Composable
private fun EventItemCard(event: PostureEvent) {
    val title = when (event.postureType) {
        "TOO_CLOSE" -> "Ngồi quá gần màn hình"
        "FORWARD_HEAD" -> "Cúi cổ quá thấp"
        "SLOUCHING" -> "Gù lưng"
        "UNEVEN_SHOULDERS" -> "Lệch vai"
        "SEDENTARY" -> "Ngồi liên tục quá lâu"
        else -> event.postureType
    }

    Card(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(title, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Text(
                    text = event.source,
                    fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.primary
                )
            }
            val distInfo = event.distanceCm?.let { "Khoảng cách: ${it} cm • " } ?: ""
            Text(
                text = "${distInfo}Duy trì: ${event.durationSec}s",
                fontSize = 13.sp,
                color = Color.DarkGray
            )
            event.timestamp?.let {
                Text(text = it, fontSize = 11.sp, color = Color.Gray)
            }
        }
    }
}