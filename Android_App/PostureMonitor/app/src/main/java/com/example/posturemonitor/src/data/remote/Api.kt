package com.example.posturemonitor

import com.example.posturemonitor.src.data.model.ConfigUpdateRequest
import com.example.posturemonitor.src.data.model.LiveResponse
import com.example.posturemonitor.src.data.model.PostureEvent
import com.example.posturemonitor.src.data.model.SimpleResponse
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface ApiService {
    @GET("api/control/live")
    suspend fun getLiveState(): LiveResponse

    @POST("api/control/config")
    suspend fun updateConfig(@Body body: ConfigUpdateRequest): SimpleResponse

    @POST("api/control/calibrate")
    suspend fun requestCalibrate(): SimpleResponse

    @GET("api/events")
    suspend fun getEvents(): List<PostureEvent>
}

object ApiClient {
    fun create(baseUrl: String): ApiService {
        val client = OkHttpClient.Builder()
            .connectTimeout(5, TimeUnit.SECONDS)
            .readTimeout(10, TimeUnit.SECONDS)
            .build()
        return Retrofit.Builder()
            .baseUrl(baseUrl.trimEnd('/') + "/")   // Retrofit yêu cầu dấu / ở cuối
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }
}

object RetrofitClient {
    private const val BASE_URL = "http://10.0.2.2:3000/"

    val api: ApiService by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }
}