"use client";

import React, { useState } from "react";
import { Bell, Camera, LogOut, Navigation, ShieldCheck, Sparkles, UserCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, resolveImageUrl } from "@/lib/api";
import { OCCASIONS, SENSITIVITIES, STYLES } from "@/lib/constants";
import { User } from "@/types";
import LocationSelector from "@/components/LocationSelector";
import { TURKEY_LOCATIONS } from "@/lib/turkeyLocations";

export default function ProfileScreen() {
  const { user, setUser, upgradeGuest, logout } = useAuth();
  const [name, setName] = useState(user?.name || "");
  const [city, setCity] = useState(user?.city || "İstanbul");
  const [district, setDistrict] = useState(user?.district || "Kadıköy");
  const [lat, setLat] = useState(user?.latitude || 40.9903);
  const [lon, setLon] = useState(user?.longitude || 29.0295);
  const [timezone, setTimezone] = useState(user?.timezone || "Europe/Istanbul");
  const [locationPermission, setLocationPermission] = useState(
    user?.location_permission || false
  );
  const [notifTime, setNotifTime] = useState(user?.notification_time || "07:00");
  const [notifEnabled, setNotifEnabled] = useState(user?.notification_enabled ?? true);
  const [preferredStyle, setPreferredStyle] = useState(
    user?.preferences?.preferred_style || "günlük"
  );
  const [sensitivity, setSensitivity] = useState(
    user?.preferences?.temperature_sensitivity || "normal"
  );
  const [occasion, setOccasion] = useState(
    user?.preferences?.occasion || "günlük_yaşam"
  );
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  // Misafir hesabını kalıcı hesaba yükseltme alanları
  const [upgradeName, setUpgradeName] = useState("");
  const [upgradeEmail, setUpgradeEmail] = useState("");
  const [upgradePassword, setUpgradePassword] = useState("");
  const [upgrading, setUpgrading] = useState(false);

  const notifyMsg = (text: string) => {
    setMsg(text);
    setTimeout(() => setMsg(""), 3500);
  };

  const handleRequestGeolocation = () => {
    if (!navigator.geolocation) {
      notifyMsg("Tarayıcınız konum özelliğini desteklemiyor.");
      return;
    }
    notifyMsg("Konumun alınıyor...");
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const newLat = pos.coords.latitude;
        const newLon = pos.coords.longitude;
        let nextCity = city;
        let nextDistrict = district;

        try {
          const geoRes = await fetch(
            `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${newLat}&longitude=${newLon}&localityLanguage=tr`
          );
          if (geoRes.ok) {
            const geo = await geoRes.json();
            const rawCity = (geo.principalSubdivision || geo.city || "").toLocaleLowerCase("tr-TR");
            const rawDistrict = (geo.locality || geo.city || "").toLocaleLowerCase("tr-TR");
            const matchedProv = TURKEY_LOCATIONS.find(
              (p) =>
                rawCity.includes(p.city.toLocaleLowerCase("tr-TR")) ||
                p.city.toLocaleLowerCase("tr-TR").includes(rawCity)
            );
            if (matchedProv) {
              nextCity = matchedProv.city;
              const matchedDist = matchedProv.districts.find(
                (d) =>
                  rawDistrict.includes(d.toLocaleLowerCase("tr-TR")) ||
                  d.toLocaleLowerCase("tr-TR").includes(rawDistrict)
              );
              nextDistrict = matchedDist || matchedProv.districts[0];
            }
          }
        } catch {
          // İl/ilçe çözümlenemezse koordinatlar yine de kaydedilir
        }

        try {
          const updated = await apiFetch<User>("/api/profile", {
            method: "PUT",
            body: JSON.stringify({
              city: nextCity,
              district: nextDistrict,
              latitude: newLat,
              longitude: newLon,
              location_permission: true,
            }),
          });
          setLat(updated.latitude);
          setLon(updated.longitude);
          setCity(updated.city);
          setDistrict(updated.district || nextDistrict);
          setLocationPermission(true);
          setUser(updated);
          notifyMsg(`Konumun ${updated.district || nextDistrict}, ${updated.city} olarak kaydedildi!`);
        } catch (err) {
          notifyMsg(err instanceof Error ? err.message : "Konum kaydedilemedi.");
        }
      },
      () => notifyMsg("Konum izni reddedildi.")
    );
  };

  const handleAvatarUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    const updated = await apiFetch<User>("/api/profile/avatar", {
      method: "POST",
      body: formData,
    });
    setUser(updated);
    notifyMsg("Profil fotoğrafı güncellendi.");
  };

  const handleRequestBrowserNotif = async () => {
    if (typeof window !== "undefined" && "Notification" in window) {
      const perm = await Notification.requestPermission();
      if (perm === "granted") {
        await apiFetch("/api/notifications/push-subscribe", {
          method: "POST",
          body: JSON.stringify({
            endpoint: `browser-${user?.id}-${Date.now()}`,
            p256dh: "",
            auth: "",
          }),
        });
        notifyMsg("Tarayıcı bildirim izni verildi!");
      } else {
        notifyMsg("Bildirim izni onaylanmadı.");
      }
    }
  };

  const handleTriggerDailyTest = async () => {
    const res = await apiFetch<{ triggered: boolean; message: string }>(
      "/api/notifications/trigger-daily",
      { method: "POST" }
    );
    notifyMsg(res.message);
  };

  const handleUpgradeGuest = async (e: React.FormEvent) => {
    e.preventDefault();
    setUpgrading(true);
    try {
      await upgradeGuest(upgradeName || name, upgradeEmail, upgradePassword);
      setName(upgradeName || name);
      notifyMsg("Hesabın kalıcı hale getirildi! Gardırobun ve kombinlerin korundu.");
    } catch (err) {
      notifyMsg(err instanceof Error ? err.message : "Hesap yükseltilemedi.");
    } finally {
      setUpgrading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const locationChanged = city !== user?.city || district !== user?.district;
      const profilePayload: Record<string, unknown> = {
        name,
        city,
        district,
        location_permission: locationPermission,
        timezone,
        notification_time: notifTime,
        notification_enabled: notifEnabled,
      };
      if (!locationChanged) {
        profilePayload.latitude = lat;
        profilePayload.longitude = lon;
      }

      const profUser = await apiFetch<User>("/api/profile", {
        method: "PUT",
        body: JSON.stringify(profilePayload),
      });
      setLat(profUser.latitude);
      setLon(profUser.longitude);

      const updated = await apiFetch<User>("/api/profile/preferences", {
        method: "PUT",
        body: JSON.stringify({
          preferred_style: preferredStyle,
          temperature_sensitivity: sensitivity,
          occasion,
          preferences: {},
          notification_time: notifTime,
          notification_enabled: notifEnabled,
          onboarding_completed: true,
        }),
      });
      setUser(updated);
      notifyMsg("Profil bilgileri başarıyla kaydedildi!");
    } catch (err) {
      notifyMsg(err instanceof Error ? err.message : "Kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {msg && (
        <div className="fixed top-20 right-4 z-50 bg-navy text-white text-xs font-medium px-4 py-3 rounded-2xl shadow-lg">
          {msg}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-widest text-charcoal/50">
            Hesap &amp; Konum
          </span>
          <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-charcoal">
            Profil &amp; Tercihler
          </h1>
          <p className="text-xs text-charcoal/65 mt-0.5">
            {user?.is_guest
              ? `Misafir Oturumu · ${district}, ${city}`
              : `${user?.email} · ${district}, ${city}`}
          </p>
        </div>

        <button
          type="button"
          onClick={logout}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-sand text-xs font-semibold text-red-600 hover:bg-red-50 transition"
        >
          <LogOut className="w-3.5 h-3.5" />
          {user?.is_guest ? "Giriş / Hesap Değiştir" : "Çıkış Yap"}
        </button>
      </div>

      {/* Misafir Kullanıcı İçin Kalıcı Hesaba Geçiş Kartı */}
      {user?.is_guest && (
        <form
          onSubmit={handleUpgradeGuest}
          className="bg-gradient-to-br from-sand/40 to-white rounded-2xl border border-sand p-5 space-y-4 shadow-sm"
        >
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-xl bg-navy text-white flex items-center justify-center shrink-0">
              <UserCheck className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-serif text-lg font-semibold text-navy">
                Misafir Olarak Kullanıyorsun
              </h2>
              <p className="text-xs text-charcoal/70 mt-0.5">
                Gardırobunu ve kombinlerini farklı cihazlardan da koruyabilmek için
                isteğe bağlı olarak e-posta ve şifre belirleyebilirsin.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <input
              type="text"
              required
              value={upgradeName}
              onChange={(e) => setUpgradeName(e.target.value)}
              placeholder="Ad Soyad"
              className="px-3.5 py-2.5 rounded-xl bg-white border border-sand text-xs focus:outline-none focus:border-navy"
            />
            <input
              type="email"
              required
              value={upgradeEmail}
              onChange={(e) => setUpgradeEmail(e.target.value)}
              placeholder="E-posta"
              className="px-3.5 py-2.5 rounded-xl bg-white border border-sand text-xs focus:outline-none focus:border-navy"
            />
            <input
              type="password"
              required
              minLength={6}
              value={upgradePassword}
              onChange={(e) => setUpgradePassword(e.target.value)}
              placeholder="Şifre (en az 6 karakter)"
              className="px-3.5 py-2.5 rounded-xl bg-white border border-sand text-xs focus:outline-none focus:border-navy"
            />
          </div>

          <button
            type="submit"
            disabled={upgrading}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-navy text-white text-xs font-semibold hover:bg-navy/90 transition"
          >
            <ShieldCheck className="w-4 h-4" />
            {upgrading ? "Hesap oluşturuluyor..." : "Kalıcı Hesaba Geç"}
          </button>
        </form>
      )}

      <form onSubmit={handleSave} className="space-y-5">
        {/* Avatar & Konum */}
        <div className="bg-white/95 rounded-2xl border border-sand/60 p-5 space-y-4 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="relative w-16 h-16 rounded-full bg-navy text-ivory flex items-center justify-center text-xl font-bold overflow-hidden shrink-0">
              {user?.avatar_url ? (
                <img
                  src={resolveImageUrl(user.avatar_url) || ""}
                  alt={user.name}
                  className="w-full h-full object-cover"
                />
              ) : (
                user?.name?.charAt(0).toUpperCase()
              )}
              <label className="absolute inset-0 bg-black/35 opacity-0 hover:opacity-100 transition flex items-center justify-center cursor-pointer">
                <Camera className="w-4 h-4 text-white" />
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={handleAvatarUpload}
                />
              </label>
            </div>
            <div className="flex-1">
              <label className="block text-xs font-medium text-charcoal/70 mb-1">
                Ad Soyad
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              />
            </div>
          </div>

          <LocationSelector
            city={city}
            district={district}
            onChange={(nextCity, nextDistrict) => {
              setCity(nextCity);
              setDistrict(nextDistrict);
            }}
          />

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <button
              type="button"
              onClick={handleRequestGeolocation}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-alabaster text-navy text-xs font-semibold hover:bg-sand/50 transition"
            >
              <Navigation className="w-3.5 h-3.5" />
              Konumumu Tarayıcıdan Güncelle
            </button>

            <div className="flex items-center gap-2">
              <span className="text-xs text-charcoal/60">Zaman Dilimi:</span>
              <input
                type="text"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                className="px-3 py-1.5 rounded-xl bg-alabaster/70 border border-sand/70 text-xs w-40"
              />
            </div>
          </div>
        </div>

        {/* Stil Tercihleri */}
        <div className="bg-white/95 rounded-2xl border border-sand/60 p-5 space-y-4 shadow-sm">
          <h2 className="font-serif text-lg font-semibold text-navy">Stil &amp; Konfor</h2>

          <div>
            <label className="block text-xs font-medium text-charcoal/70 mb-1.5">
              Giyim Tarzı
            </label>
            <div className="flex flex-wrap gap-1.5">
              {STYLES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setPreferredStyle(s.id)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                    preferredStyle === s.id
                      ? "bg-navy text-white border-navy"
                      : "bg-alabaster text-charcoal border-sand/70"
                  }`}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal/70 mb-1.5">
              Soğuk Hassasiyeti
            </label>
            <div className="flex flex-wrap gap-2">
              {SENSITIVITIES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setSensitivity(s.id)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                    sensitivity === s.id
                      ? "bg-navy text-white border-navy"
                      : "bg-alabaster text-charcoal border-sand/70"
                  }`}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal/70 mb-1.5">
              Ortam Tercihi
            </label>
            <div className="flex flex-wrap gap-1.5">
              {OCCASIONS.map((o) => (
                <button
                  key={o.id}
                  type="button"
                  onClick={() => setOccasion(o.id)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                    occasion === o.id
                      ? "bg-navy text-white border-navy"
                      : "bg-alabaster text-charcoal border-sand/70"
                  }`}
                >
                  {o.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Otomatik Günlük Kombin & Bildirimler */}
        <div className="bg-white/95 rounded-2xl border border-sand/60 p-5 space-y-4 shadow-sm">
          <h2 className="font-serif text-lg font-semibold text-navy">
            Günlük Otomatik Kombin &amp; Bildirimler
          </h2>

          <div className="flex flex-wrap items-center justify-between gap-4">
            <label className="flex items-center gap-2.5 text-sm font-medium text-charcoal cursor-pointer">
              <input
                type="checkbox"
                checked={notifEnabled}
                onChange={(e) => setNotifEnabled(e.target.checked)}
                className="w-4 h-4 accent-navy"
              />
              Günlük otomatik kombin bildirimleri açık
            </label>

            <div className="flex items-center gap-2">
              <span className="text-xs text-charcoal/70">Bildirim Saati:</span>
              <input
                type="time"
                value={notifTime}
                onChange={(e) => setNotifTime(e.target.value)}
                className="px-3 py-1.5 rounded-xl bg-alabaster border border-sand text-sm font-semibold text-navy"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleRequestBrowserNotif}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-alabaster text-navy text-xs font-semibold hover:bg-sand/50 transition"
            >
              <Bell className="w-3.5 h-3.5" />
              Tarayıcı Bildirim İzni Ver
            </button>

            <button
              type="button"
              onClick={handleTriggerDailyTest}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-pastel-blue/35 text-navy text-xs font-semibold hover:bg-pastel-blue/50 transition"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Otomatik Kombini Şimdi Test Et
            </button>
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="w-full py-3.5 rounded-2xl bg-navy text-white text-sm font-semibold hover:bg-navy/90 transition shadow-sm"
        >
          {saving ? "Kaydediliyor..." : "Tüm Ayarları Kaydet"}
        </button>
      </form>
    </div>
  );
}
