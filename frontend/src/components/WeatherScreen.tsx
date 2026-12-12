"use client";

import React, { useEffect, useState } from "react";
import { CloudRain, Droplets, Sunrise, Sunset, Thermometer, Wind } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { WeatherSummary } from "@/types";
import HourlyChart from "@/components/HourlyChart";

export default function WeatherScreen() {
  const [weather, setWeather] = useState<WeatherSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<WeatherSummary>("/api/weather/current")
      .then(setWeather)
      .catch((err) => setError(err instanceof Error ? err.message : "Hava durumu alınamadı."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="py-16 text-center text-sm text-charcoal/60">
        Hava durumu verileri alınıyor...
      </div>
    );
  }

  if (error || !weather) {
    return (
      <div className="bg-white rounded-3xl border border-sand/60 p-8 text-center text-sm text-red-600">
        {error || "Hava durumu bilgisi yüklenemedi."}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-navy">
          {weather.city} Hava Durumu
        </h1>
        <p className="text-xs text-charcoal/70 mt-0.5">
          {weather.date} · {weather.condition_label}
        </p>
      </div>

      {weather.is_cached_fallback && weather.fallback_notice && (
        <div className="rounded-2xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs text-amber-800">
          {weather.fallback_notice}
        </div>
      )}

      {/* Ana İstatistikler */}
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <Thermometer className="w-4 h-4 text-navy" />
            Anlık / Hissedilen
          </div>
          <p className="text-2xl font-bold text-navy mt-1.5">
            {Math.round(weather.temperature)}°C{" "}
            <span className="text-sm font-medium text-charcoal/60">
              ({Math.round(weather.feels_like)}°C)
            </span>
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <CloudRain className="w-4 h-4 text-navy" />
            Yağış Olasılığı
          </div>
          <p className="text-2xl font-bold text-navy mt-1.5">
            %{Math.round(weather.precipitation_probability)}
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <Wind className="w-4 h-4 text-navy" />
            Rüzgâr
          </div>
          <p className="text-2xl font-bold text-navy mt-1.5">
            {Math.round(weather.wind_speed)} km/sa
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <Droplets className="w-4 h-4 text-navy" />
            Nem
          </div>
          <p className="text-2xl font-bold text-navy mt-1.5">
            %{Math.round(weather.humidity)}
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <Sunrise className="w-4 h-4 text-navy" />
            Gün Doğumu
          </div>
          <p className="text-xl font-bold text-navy mt-1.5">{weather.sunrise || "—"}</p>
        </div>

        <div className="bg-white rounded-2xl border border-sand/60 p-4">
          <div className="flex items-center gap-2 text-xs text-charcoal/60">
            <Sunset className="w-4 h-4 text-navy" />
            Gün Batımı
          </div>
          <p className="text-xl font-bold text-navy mt-1.5">{weather.sunset || "—"}</p>
        </div>
      </div>

      {/* Sabah / Öğlen / Akşam Özeti */}
      <div className="bg-white rounded-3xl border border-sand/60 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-serif text-lg font-semibold text-navy">
            Saatlik Sıcaklık &amp; Gün İçi Analiz
          </h2>
          <div className="flex gap-3 text-xs font-medium text-charcoal/75">
            <span>Sabah: {Math.round(weather.morning_temp)}°C</span>
            <span>Öğlen: {Math.round(weather.noon_temp)}°C</span>
            <span>Akşam: {Math.round(weather.evening_temp)}°C</span>
          </div>
        </div>

        <HourlyChart hourly={weather.hourly} />

        <div className="rounded-2xl bg-alabaster/80 border border-sand/50 p-4">
          <p className="text-xs font-semibold text-navy mb-1">Gün İçi Kombin Tavsiyesi</p>
          <p className="text-sm text-charcoal/85 leading-relaxed">{weather.day_advice}</p>
        </div>
      </div>
    </div>
  );
}
