package com.example.posturemonitor.src.ui.dashboard

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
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
import com.example.posturemonitor.src.viewmodel.MainViewModel

@Composable
fun DashboardScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val live = state.live

    val (label, statusColor) = when (live.postureType) {
        "GOOD" -> "Tư thế chuẩn" to Color(0xFF2E7D32)
        "TOO_CLOSE" -> "Ngồi quá gần màn hình!" to Color(0xFFC62828)
        "FORWARD_HEAD" -> "Đang cúi cổ" to Color(0xFFEF6C00)
        "SLOUCHING" -> "Đang gù lưng" to Color(0xFFD84315)
        "UNEVEN_SHOULDERS" -> "Đang lệch vai" to Color(0xFFF9A825)
        "SEDENTARY" -> "Ngồi quá lâu, cần nghỉ!" to Color(0xFF6A1B9A)
        else -> live.postureType to Color.Gray
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        // Header trạng thái kết nối
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("Giám sát AIoT", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Text(
                text = if (state.isConnected) "● Online" else "● Offline",
                color = if (state.isConnected) Color(0xFF2E7D32) else Color.Red,
                fontWeight = FontWeight.Medium
            )
        }

        // Thẻ trạng thái Live
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = statusColor.copy(alpha = 0.12f))
        ) {
            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("TRẠNG THÁI HIỆN TẠI", fontSize = 12.sp, color = Color.Gray)
                Text(label, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = statusColor)

                HorizontalDivider()

                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column {
                        Text("Cảm biến siêu âm", fontSize = 12.sp, color = Color.Gray)
                        Text(
                            text = live.distanceCm?.let { "${it} cm" } ?: "Chưa có tín hiệu",
                            fontSize = 18.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                    Column(horizontalAlignment = Alignment.End) {
                        Text("Ngồi liên tục", fontSize = 12.sp, color = Color.Gray)
                        Text(
                            text = "${live.sittingMinutes} / ${state.config.sedentaryLimitMin} phút",
                            fontSize = 18.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }
            }
        }

        // Thẻ Điểm sức khỏe tư thế & Nút hiệu chuẩn nhanh
        Card(modifier = Modifier.fillMaxWidth()) {
            Row(
                modifier = Modifier.fillMaxWidth().padding(16.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text("Điểm tư thế hôm nay", fontSize = 14.sp, color = Color.Gray)
                    Text(
                        text = "${state.postureScore} / 100",
                        fontSize = 28.sp,
                        fontWeight = FontWeight.Bold,
                        color = if (state.postureScore >= 80) Color(0xFF2E7D32) else Color(0xFFEF6C00)
                    )
                }
                Button(onClick = { viewModel.triggerCalibrate() }) {
                    Text("Hiệu chuẩn chuẩn")
                }
            }
        }

        // Thông báo phản hồi lệnh
        state.statusMessage?.let { msg ->
            Text(msg, color = MaterialTheme.colorScheme.primary, fontSize = 13.sp)
        }

        // Thống kê phân loại lỗi
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Phân tích lỗi ghi nhận", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    TextButton(onClick = { viewModel.refreshEvents() }) { Text("Làm mới") }
                }

                if (state.errorBreakdown.isEmpty()) {
                    Text("Chưa có lỗi tư thế nào được ghi nhận.", color = Color.Gray, fontSize = 14.sp)
                } else {
                    state.errorBreakdown.forEach { (type, count) ->
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(mapTypeToVietnamese(type))
                            Text("$count lần", fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}

private fun mapTypeToVietnamese(type: String): String = when (type) {
    "TOO_CLOSE" -> "Quá gần màn hình (HC-SR04)"
    "FORWARD_HEAD" -> "Cúi cổ (MediaPipe)"
    "SLOUCHING" -> "Gù lưng (MediaPipe)"
    "UNEVEN_SHOULDERS" -> "Lệch vai (MediaPipe)"
    "SEDENTARY" -> "Ngồi quá lâu"
    else -> type
}