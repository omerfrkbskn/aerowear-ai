"use client";

import React, { useState } from "react";
import { Check, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { OCCASIONS, SENSITIVITIES, STYLES } from "@/lib/constants";
import { User } from "@/types";

export default function OnboardingWizard() {
  const { user, setUser } = useAuth();
  const [preferredStyle, setPreferredStyle] = useState(
    user?.preferences?.preferred_style || "günlük"
  );
  const [sensitivity, setSensitivity] = useState(
    user?.preferences?.temperature_sensitivity || "normal"
  );
  const [occasion, setOccasion] = useState(
    user?.preferences?.occasion || "günlük_yaşam"
  );
  const [notificationTime, setNotificationTime] = useState(
    user?.notification_time || "07:00"
  );
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await apiFetch<User>("/api/profile/preferences", {
        method: "PUT",
        body: JSON.stringify({
          preferred_style: preferredStyle,
          temperature_sensitivity: sensitivity,
          occasion,
          preferences: {},
          notification_time: notificationTime,
          notification_enabled: true,
          onboarding_completed: true,
        }),
      });
      setUser(updated);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-ivory flex items-center justify-center px-4 py-10">
      <form
        onSubmit={handleSave}
        className="w-full max-w-xl bg-white rounded-3xl shadow-sm border border-sand/60 p-6 sm:p-9 space-y-7"
      >
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-pastel-blue/30 text-navy text-xs font-semibold mb-3">
            <Sparkles className="w-3.5 h-3.5" />
            Stil Profilini Oluşturalım
          </div>
          <h2 className="font-serif text-2xl sm:text-3xl font-semibold text-navy">
            Hoş geldin, {user?.name}
          </h2>
          <p className="text-sm text-charcoal/70 mt-1">
            Sana özel günlük kombinler hazırlayabilmemiz için 4 kısa soruyu yanıtla.
          </p>
        </div>

        {/* 1. Tarz */}
        <div>
          <label className="block text-sm font-semibold text-navy mb-2.5">
            1. Hangi tarz giyinmeyi tercih ediyorsun?
          </label>
          <div className="flex flex-wrap gap-2">
            {STYLES.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setPreferredStyle(s.id)}
                className={`px-3.5 py-2 rounded-xl text-xs font-medium border transition ${
                  preferredStyle === s.id
                    ? "bg-navy text-white border-navy"
                    : "bg-alabaster/70 text-charcoal border-sand/70 hover:border-navy/40"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        {/* 2. Soğuk hassasiyeti */}
        <div>
          <label className="block text-sm font-semibold text-navy mb-2.5">
            2. Soğuğa karşı hassasiyetin nasıl?
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {SENSITIVITIES.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSensitivity(item.id)}
                className={`p-3 rounded-2xl border text-left transition ${
                  sensitivity === item.id
                    ? "bg-navy text-white border-navy"
                    : "bg-alabaster/60 text-charcoal border-sand/70"
                }`}
              >
                <p className="text-xs font-semibold">{item.label}</p>
                <p
                  className={`text-[11px] mt-1 ${
                    sensitivity === item.id ? "text-white/80" : "text-charcoal/60"
                  }`}
                >
                  {item.desc}
                </p>
              </button>
            ))}
          </div>
        </div>

        {/* 3. Ortam */}
        <div>
          <label className="block text-sm font-semibold text-navy mb-2.5">
            3. Hangi ortamlarda kombin önerisi istersin?
          </label>
          <div className="flex flex-wrap gap-2">
            {OCCASIONS.map((o) => (
              <button
                key={o.id}
                type="button"
                onClick={() => setOccasion(o.id)}
                className={`px-3.5 py-2 rounded-xl text-xs font-medium border transition ${
                  occasion === o.id
                    ? "bg-navy text-white border-navy"
                    : "bg-alabaster/70 text-charcoal border-sand/70"
                }`}
              >
                {o.label}
              </button>
            ))}
          </div>
        </div>

        {/* 4. Bildirim Saati */}
        <div>
          <label className="block text-sm font-semibold text-navy mb-2">
            4. Günlük kombin bildirimi saat kaçta gelsin?
          </label>
          <input
            type="time"
            value={notificationTime}
            onChange={(e) => setNotificationTime(e.target.value)}
            className="px-4 py-2.5 rounded-xl bg-alabaster border border-sand text-sm font-semibold text-navy focus:outline-none focus:border-navy"
          />
        </div>

        <button
          type="submit"
          disabled={saving}
          className="w-full py-3.5 rounded-2xl bg-navy text-white text-sm font-semibold hover:bg-navy/90 transition flex items-center justify-center gap-2"
        >
          <Check className="w-4 h-4" />
          {saving ? "Kaydediliyor..." : "Tercihlerimi Kaydet ve Başla"}
        </button>
      </form>
    </div>
  );
}
