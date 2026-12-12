"use client";

import React from "react";
import { HourlyForecastItem } from "@/types";

interface HourlyChartProps {
  hourly: HourlyForecastItem[];
}

export default function HourlyChart({ hourly }: HourlyChartProps) {
  // 3 saatlik dilimleri seçerek temiz bir grafik oluştur
  const sampled = hourly.filter((_, idx) => idx % 3 === 0).slice(0, 8);
  if (sampled.length === 0) {
    return (
      <div className="text-sm text-charcoal/60 py-6 text-center">
        Saatlik hava tahmini verisi henüz yüklenmedi.
      </div>
    );
  }

  const temps = sampled.map((h) => h.temperature);
  const minT = Math.min(...temps) - 2;
  const maxT = Math.max(...temps) + 2;
  const range = Math.max(1, maxT - minT);

  const width = 560;
  const height = 150;
  const padX = 32;
  const padY = 26;

  const points = sampled.map((item, idx) => {
    const x =
      sampled.length === 1
        ? width / 2
        : padX + (idx / (sampled.length - 1)) * (width - padX * 2);
    const y = height - padY - ((item.temperature - minT) / range) * (height - padY * 2);
    return { x, y, item };
  });

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");

  return (
    <div className="w-full overflow-x-auto">
      <div className="min-w-[460px]">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-40">
          <defs>
            <linearGradient id="tempFill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor ="#2C2623" stopOpacity="0.18" />
        <stop offset="100%" stopColor ="#2C2623" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {points.length > 1 && (
            <polygon
              fill="url(#tempFill)"
              points={`${points[0].x},${height - padY} ${polylinePoints} ${
                points[points.length - 1].x
              },${height - padY}`}
            />
          )}

          <polyline
            fill="none"
            stroke="#2C2623"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={polylinePoints}
          />

          {points.map((p, idx) => (
            <g key={idx}>
              <circle cx={ p.x } cy = { p.y } r = "4" fill = "#FAF9F6" stroke ="#2C2623" strokeWidth="2.5" />
              <text
                x={p.x}
                y={p.y - 10}
                textAnchor="middle"
                className="fill-navy text-[11px] font-semibold"
              >
                {Math.round(p.item.temperature)}°
              </text>
              <text
                x={p.x}
                y={height - 6}
                textAnchor="middle"
                className="fill-charcoal/60 text-[10px]"
              >
                {p.item.hour}
              </text>
            </g>
          ))}
        </svg>

        <div className="grid grid-cols-4 sm:grid-cols-8 gap-2 mt-2">
          {sampled.map((h) => (
            <div
              key={h.time}
              className="bg-alabaster/80 rounded-xl px-2 py-2 text-center border border-sand/40"
            >
              <p className="text-[11px] text-charcoal/60 font-medium">{h.hour}</p>
              <p className="text-sm font-bold text-navy">{Math.round(h.temperature)}°C</p>
              <p className="text-[10px] text-charcoal/60">
                💧 %{Math.round(h.precipitation_probability)}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
