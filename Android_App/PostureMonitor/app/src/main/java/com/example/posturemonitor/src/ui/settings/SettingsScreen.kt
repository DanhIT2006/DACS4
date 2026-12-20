package com.example.posturemonitor.src.ui.settings

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.posturemonitor.src.viewmodel.MainViewModel
import kotlin.math.roundToInt

@Composable
fun SettingsScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val cfg = state.config

    var minDist by remember(cfg.minDistanceCm) { mutableFloatStateOf(cfg.minDistanceCm.toFloat()) }
    var delaySec by remember(cfg.alertDelaySec) { mutableFloatStateOf(cfg.alertDelaySec.toFloat()) }
    var sedentaryMin by remember(cfg.sedentaryLimitMin) { mutableFloatStateOf(cfg.sedentaryLimitMin.toFloat()) }
    var isMuted by remember(cfg.isMuted) { mutableStateOf(cfg.isMuted) }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text("Cài đặt hệ thống AIoT", fontSize = 22.sp, fontWeight = FontWeight.Bold)

        // 1. Ngưỡng cảm biến siêu âm
        Column {
            Text("Khoảng cách tối thiểu (HC-SR04): ${minDist.roundToInt()} cm", fontWeight = FontWeight.Medium)
            Slider(value = minDist, onValueChange = { minDist = it }, valueRange = 30f..70f)
        }

        // 2. Độ trễ chống báo giả
        Column {
            Text("Báo lỗi sau khi ngồi sai liên tục: ${delaySec.roundToInt()} giây", fontWeight = FontWeight.Medium)
            Slider(value = delaySec, onValueChange = { delaySec = it }, valueRange = 3f..15f)
        }

        // 3. Nhắc đứng dậy nghỉ giải lao
        Column {
            Text("Nhắc nghỉ giải lao sau: ${sedentaryMin.roundToInt()} phút", fontWeight = FontWeight.Medium)
            Slider(value = sedentaryMin, onValueChange = { sedentaryMin = it }, valueRange = 15f..90f)
        }

        // 4. Chế độ tập trung (Tắt loa DFPlayer / PC)
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text("Chế độ tập trung (Tắt âm thanh)", fontWeight = FontWeight.Medium)
                Text("Chỉ ghi log lên App, không phát loa nhắc", fontSize = 12.sp)
            }
            Switch(checked = isMuted, onCheckedChange = { isMuted = it })
        }

        Spacer(modifier = Modifier.height(8.dp))

        Button(
            modifier = Modifier.fillMaxWidth(),
            onClick = {
                viewModel.updateConfig(
                    minDist = minDist.roundToInt(),
                    delaySec = delaySec.roundToInt(),
                    sedentaryMin = sedentaryMin.roundToInt(),
                    isMuted = isMuted
                )
            }
        ) {
            Text("Lưu cấu hình")
        }

        OutlinedButton(
            modifier = Modifier.fillMaxWidth(),
            onClick = { viewModel.triggerCalibrate() }
        ) {
            Text("Hiệu chuẩn lại tư thế chuẩn từ xa")
        }

        state.statusMessage?.let { msg ->
            Text(msg, color = MaterialTheme.colorScheme.primary, fontSize = 13.sp)
        }
    }
}