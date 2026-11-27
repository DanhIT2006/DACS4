package com.example.posturemonitor

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp

@Composable
fun SettingsScreen(
    state: UiState,
    onSave: (url: String, userId: String) -> Unit,
    onTest: (url: String, onResult: (String) -> Unit) -> Unit,
) {
    var url by remember(state.serverUrl) { mutableStateOf(state.serverUrl) }
    var userId by remember(state.userId) { mutableStateOf(state.userId) }
    var message by remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Cài đặt", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)

        OutlinedTextField(
            value = url,
            onValueChange = { url = it },
            label = { Text("Địa chỉ server") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
            modifier = Modifier.fillMaxWidth(),
        )
        Text(
            "• Máy ảo Android: http://10.0.2.2:3000\n" +
                "• Điện thoại thật: http://<IP-máy-tính>:3000 (cùng WiFi với máy tính)",
            style = MaterialTheme.typography.bodySmall,
        )

        OutlinedTextField(
            value = userId,
            onValueChange = { userId = it },
            label = { Text("Mã người dùng (userId)") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                onSave(url, userId)
                message = "Đã lưu cài đặt"
            }) { Text("Lưu") }
            OutlinedButton(onClick = {
                message = "Đang kiểm tra..."
                onTest(url) { result -> message = result }
            }) { Text("Kiểm tra kết nối") }
        }

        if (message.isNotEmpty()) Text(message)

        Text(
            "Trạng thái realtime: ${if (state.connected) "đã kết nối" else "chưa kết nối"}",
            style = MaterialTheme.typography.bodySmall,
        )
    }
}
