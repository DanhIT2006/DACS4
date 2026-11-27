package com.example.posturemonitor

import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface ApiService {
    @GET("api/health")
    suspend fun health(): HealthResponse

    @GET("api/stats")
    suspend fun stats(
        @Query("userId") userId: String,
        @Query("range") range: String,
    ): StatsResponse

    @GET("api/history")
    suspend fun history(
        @Query("userId") userId: String,
        @Query("page") page: Int,
        @Query("limit") limit: Int,
    ): HistoryResponse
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
