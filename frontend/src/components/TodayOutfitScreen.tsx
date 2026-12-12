"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Bell,
  CloudRain,
  Compass,
  Heart,
  MapPin,
  RefreshCw,
  Share2,
  Shirt,
  Sparkles,
  Sun,
  ThumbsUp,
  Wind,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, resolveImageUrl } from "@/lib/api";
import { FEEDBACK_OPTIONS, getCategoryLabel, getColorSwatchHex } from "@/lib/constants";
import { NotificationItem, Outfit, OutfitGenerationResponse, WeatherSummary } from "@/types";
import { NavTab } from "@/components/BottomNav";

interface TodayOutfitScreenProps {
  onNavigate: (tab: NavTab) => void;
  onNotificationsLoaded?: (unread: number) => void;
}

export default function TodayOutfitScreen({
  onNavigate,
  onNotificationsLoaded,
}: TodayOutfitScreenProps) {
  const { user } = useAuth();
  const [weather, setWeather] = useState<WeatherSummary | null>(null);
  const [outfit, setOutfit] = useState<Outfit | null>(null);
  const [missingMessage, setMissingMessage] = useState("");
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [showNotifs, setShowNotifs] = useState(false);
  const [loading, setLoading] = useState(true);
  const [altLoading, setAltLoading] = useState(false);
  const [toast, setToast] = useState("");

  const showToastMsg = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3200);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [wRes, oRes, nRes] = await Promise.all([
        apiFetch<WeatherSummary>("/api/weather/current"),
        apiFetch<OutfitGenerationResponse>("/api/outfits/today"),
        apiFetch<NotificationItem[]>("/api/notifications"),
      ]);
      setWeather(wRes);
      setOutfit(oRes.outfit);
      setMissingMessage(oRes.outfit ? "" : oRes.message);
      setNotifications(nRes);
      onNotificationsLoaded?.(nRes.filter((n) => !n.is_read).length);
    } catch (err) {
      setMissingMessage(
        err instanceof Error ? err.message : "Veriler yüklenirken bir sorun oluştu."
      );
    } finally {
      setLoading(false);
    }
  }, [onNotificationsLoaded]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAlternative = async () => {
    setAltLoading(true);
    try {
      const res = await apiFetch<OutfitGenerationResponse>("/api/outfits/alternative", {
        method: "POST",
      });
      if (res.outfit) {
        setOutfit(res.outfit);
        setMissingMessage("");
        showToastMsg("Önceki kombin korundu, yeni alternatif hazırlandı.");
      } else {
        showToastMsg(res.message);
      }
    } catch (err) {
      showToastMsg(err instanceof Error ? err.message : "Alternatif oluşturulamadı.");
    } finally {
      setAltLoading(false);
    }
  };

  const handleToggleFavorite = async () => {
    if (!outfit) return;
    const updated = await apiFetch<Outfit>(`/api/outfits/${outfit.id}/favorite`, {
      method: "POST",
    });
    setOutfit(updated);
    showToastMsg(updated.favorite ? "Kombin favorilere eklendi." : "Favorilerden çıkarıldı.");
  };

  const handleLikeFeedback = async (rating = "cok_begendim") => {
    if (!outfit) return;
    await apiFetch(`/api/outfits/${outfit.id}/feedback`, {
      method: "POST",
      body: JSON.stringify({ rating, feedback: "" }),
    });
    showToastMsg("Geri bildirimin kaydedildi! Sonraki önerilerde kullanılacak.");
    loadData();
  };

  const handleShare = async () => {
    if (!outfit) return;
    const itemsText = outfit.items.map((i) => i.clothing_item.name).join(", ");
    const shareText = `Aerowear AI Bugünün Kombini (${outfit.date}): ${itemsText} — ${outfit.explanation}`;
    if (navigator.share) {
      try {
        await navigator.share({ title: "Aerowear AI Kombini", text: shareText });
        return;
      } catch {
        // Panoya kopyala
      }
    }
        await navigator.clipboard.writeText(shareText);
        showToastMsg("Kombin detayları panoya kopyalandı!");
    };

    const handleMarkRead = async (id: number) => {
        await apiFetch(`/api/notifications/${id}/read`, { method: "POST" });
        const next = notifications.map((n) => (n.id === id ? { ...n, is_read: true } : n));
        setNotifications(next);
        onNotificationsLoaded?.(next.filter((n) => !n.is_read).length);
    };

    const todayFormatted = new Date().toLocaleDateString("tr-TR", {
        weekday: "long",
        day: "numeric",
        month: "long",
    });
    const unreadCount = notifications.filter((n) => !n.is_read).length;
    const locationText =
        user?.district && user.district.toLowerCase() !== user.city.toLowerCase()
            ? `${user.district}, ${user.city}`
            : user?.city || "İstanbul";

    return (
    <div className="space-y-6 pb-4">
      {toast && (
        <div className="fixed top-20 right-4 z-50 bg-navy text-white text-xs font-medium px-4 py-3 rounded-2xl shadow-lg">
          {toast}
        </div>
      )}

      {/* Üst Başlık ve Konum */}
      <header className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-charcoal/55 capitalize tracking-wide">
            {todayFormatted}
          </p>
          <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-charcoal mt-0.5">
            {user?.is_guest
              ? "Günaydın, Hoş Geldin"
              : `Günaydın, ${user?.name?.split(" ")[0]}`}
          </h1>
          <button
            type="button"
            onClick={() => onNavigate("profile")}
            className="mt-1.5 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/80 border border-sand/70 text-xs font-medium text-navy hover:bg-sand/30 transition"
          >
            <MapPin className="w-3.5 h-3.5 text-navy" />
            <span>{locationText}</span>
          </button>
        </div>

        <div className="flex items-center gap-2.5">
          {user?.is_guest && (
            <button
              type="button"
              onClick={() => onNavigate("profile")}
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-sand/50 hover:bg-sand/80 text-xs font-semibold text-navy transition"
            >
              Misafir Modu · Hesap Oluştur
            </button>
          )}

          <div className="relative">
            <button
              type="button"
              onClick={() => setShowNotifs((s) => !s)}
              className="w-10 h-10 rounded-full bg-white/90 border border-sand/70 flex items-center justify-center text-navy shadow-sm hover:bg-alabaster relative transition"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-navy text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>

            {showNotifs && (
              <div className="absolute right-0 mt-2 w-80 max-w-[calc(100vw-2rem)] bg-white rounded-2xl border border-sand shadow-xl z-40 p-3 space-y-2 max-h-80 overflow-y-auto">
                <p className="text-xs font-semibold text-navy px-1">Bildirimler</p>
                {notifications.length === 0 ? (
                  <p className="text-xs text-charcoal/60 px-1 py-3">Henüz bildirim yok.</p>
                ) : (
                  notifications.map((n) => (
                    <button
                      key={n.id}
                      type="button"
                      onClick={() => handleMarkRead(n.id)}
                      className={`w-full text-left p-2.5 rounded-xl text-xs transition ${
                        n.is_read
                          ? "bg-alabaster/40 text-charcoal/70"
                          : "bg-pastel-blue/25 text-navy font-medium"
                      }`}
                    >
                      <p className="font-semibold">{n.title}</p>
                      <p className="mt-0.5 leading-relaxed">{n.message}</p>
                    </button>
                  ))
                )}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => onNavigate("profile")}
            className="w-10 h-10 rounded-full bg-navy text-ivory overflow-hidden border border-sand flex items-center justify-center font-semibold text-sm shadow-sm hover:scale-105 transition"
          >
            {user?.avatar_url ? (
              <img
                src={resolveImageUrl(user.avatar_url) || ""}
                alt={user.name}
                className="w-full h-full object-cover"
              />
            ) : (
              user?.name?.charAt(0).toUpperCase()
            )}
          </button>
        </div>
      </header>

{/* 2 Sütunlu Kuzey Minimalizmi Düzeni (Sol: Dikey Hava Paneli | Sağ: Günün Kombini) */ }
<div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start" >
{/* Sol Sütun: Dikey Espresso Hava & Saatlik Durum Paneli */ }
{
    weather && (
        <aside className="lg:col-span-4 rounded-2xl bg-gradient-to-b from-[#2C2623] via-[#352E2A] to-[#231E1B] text-white p-6 border border-[#3E3631] shadow-md space-y-5" >
        {
            weather.is_cached_fallback && weather.fallback_notice && (
                <div className="rounded-xl bg-white/10 px-3 py-2 text-xs text-white/90">
                { weather.fallback_notice }
                    </div>
            )
        }

            < div >
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/10 text-[11px] font-medium text-[#E5DDD0]" >
                <Sun className="w-3.5 h-3.5" />
                { weather.condition_label }
                    </div>
                    < div className = "flex items-baseline gap-2.5 mt-3" >
                        <span className="text-4xl font-bold tracking-tight" >
                        { Math.round(weather.temperature) }°C
                            </span>
                            < span className = "text-xs text-white/75" >
                                Hissedilen { Math.round(weather.feels_like) }°C
                                    </span>
                                    </div>
                                    < p className = "text-xs text-white/65 mt-1" >
                                    { locationText } · Min { Math.round(weather.temp_min) }°C / Maks{ " " }
    { Math.round(weather.temp_max) }°C
        </p>
        </div>

        < div className = "space-y-2.5 text-xs" >
            <div className="bg-white/5 border border-white/10 rounded-xl px-4 py-3 flex items-center justify-between" >
                <div className="flex items-center gap-2 text-white/75" >
                    <CloudRain className="w-4 h-4 text-[#E5DDD0]" />
                        <span>Yağış İhtimali </span>
                            </div>
                            < span className = "font-semibold text-sm" >
                  % { Math.round(weather.precipitation_probability) }
                                </span>
                                </div>
                                < div className = "bg-white/5 border border-white/10 rounded-xl px-4 py-3 flex items-center justify-between" >
                                    <div className="flex items-center gap-2 text-white/75" >
                                        <Wind className="w-4 h-4 text-[#E5DDD0]" />
                                            <span>Rüzgâr Hızı </span>
                                                </div>
                                                < span className = "font-semibold text-sm" >
                                                { Math.round(weather.wind_speed) } km / sa
                                                    </span>
                                                    </div>
                                                    </div>

    {/* Saatlik Durum Özeti */ }
    <div className="pt-3 border-t border-white/10 space-y-2.5" >
        <div className="flex items-center justify-between" >
            <span className="text-xs font-semibold text-[#E5DDD0]" > Saatlik Durum </span>
                < button
    type = "button"
    onClick = {() => onNavigate("weather")
}
className = "text-[11px] text-white/70 hover:text-white underline"
    >
    Detaylı →
</button>
    </div>
    < div className = "grid grid-cols-5 gap-1.5 text-center" >
    {
        weather.hourly
            .filter((_, idx) => idx % 3 === 0)
            .slice(0, 5)
            .map((h) => (
                <div
                      key= { h.time }
                      className = "rounded-xl bg-white/5 border border-white/10 py-2 px-1"
                >
                <p className="text-[10px] text-white/60" >
                { h.time.includes("T") ? h.time.split("T")[1].slice(0, 5) : h.time }
                </p>
            < p className = "text-xs font-bold mt-1" > { Math.round(h.temperature) }°</p>
            </div>
            ))
    }
        </div>
        </div>

{/* Gün İçi Tavsiye */ }
<div className="rounded-xl bg-white/5 border border-white/10 p-3.5 flex items-start gap-2.5" >
    <Compass className="w-4 h-4 text-[#E5DDD0] shrink-0 mt-0.5" />
        <p className="text-xs text-white/85 leading-relaxed" > { weather.day_advice } </p>
            </div>
            </aside>
        )}

{/* Sağ Sütun: Günün Kombini Vitrini */ }
<div className={ weather ? "lg:col-span-8" : "lg:col-span-12" }>
    {
        loading?(
            <div className = "bg-white rounded-2xl border border-sand p-6 space-y-4 animate-pulse" >
                <div className="h-6 w-44 bg-alabaster rounded-lg" />
    <div className="grid grid-cols-2 md:grid-cols-3 gap-3.5" >
    {
        [1, 2, 3].map((k) => (
            <div key= { k } className = "aspect-[4/5] rounded-xl bg-alabaster" />
                ))
    }
        </div>
        </div>
          ) : outfit ? (
    <section className= "bg-white rounded-2xl border border-sand p-5 sm:p-6 shadow-sm space-y-5" >
    <div className="flex flex-wrap items-center justify-between gap-3" >
        <div>
        <span className="text-[11px] font-semibold uppercase tracking-widest text-charcoal/50" >
            Kişisel Stil Kürasyonu
                </span>
                < h2 className = "font-serif text-2xl font-semibold text-navy flex items-center gap-2 mt-0.5" >
                    <Sparkles className="w-5 h-5 text-navy" />
                        Günün Kombini
                            </h2>
                            </div>
                            < span className = "px-3.5 py-1.5 rounded-xl bg-alabaster border border-sand text-navy text-xs font-bold" >
                                Uyum Puanı: { Math.round(outfit.outfit_score) }/100
                                    </span>
                                    </div>

{/* Kolaj Grid */ }
<div className="grid grid-cols-2 sm:grid-cols-3 gap-4" >
{
    outfit.items.map((oi) => {
        const img = resolveImageUrl(oi.clothing_item.image_url);
        return (
            <div
                      key= { oi.id }
        className = "group rounded-xl bg-ivory border border-sand overflow-hidden flex flex-col hover:shadow-md transition-all"
            >
            <div className="aspect-[4/5] bg-alabaster flex items-center justify-center overflow-hidden relative" >
                {
                    img?(
                          <img
                            src = { img }
                            alt = { oi.clothing_item.name }
                            className = "w-full h-full object-cover group-hover:scale-105 transition duration-500"
                            />
                        ): (
                            <div className = "flex flex-col items-center justify-center text-navy/30">
                            <Shirt className = "w-10 h-10 mb-1" />
                <span className="text-[11px] font-medium" >
                { oi.clothing_item.subcategory }
                    </span>
                    </div>
                        )
}
    < span className = "absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-lg bg-white/95 border border-sand/60 text-[10px] font-semibold text-navy shadow-sm" >
    { getCategoryLabel(oi.role) }
        </span>
        </div>
        < div className = "p-3 bg-white flex items-center justify-between gap-2 border-t border-sand/50" >
            <div className="min-w-0" >
                <p className="text-xs font-semibold text-charcoal truncate" >
                { oi.clothing_item.name }
                    </p>
                    < p className = "text-[11px] text-charcoal/55 capitalize" >
                    { oi.clothing_item.color } · { oi.clothing_item.style }
</p>
    </div>
    < span
className = "w-3.5 h-3.5 rounded-full border border-charcoal/20 shrink-0"
style = {{
    backgroundColor: getColorSwatchHex(oi.clothing_item.color),
                          }}
                        />
    </div>
    </div>
                  );
                })}
</div>

    < div className = "rounded-xl bg-alabaster border border-sand/70 p-4" >
        <p className="text-sm text-charcoal leading-relaxed" > { outfit.explanation } </p>
            </div>

{/* Aksiyon Butonları */ }
<div className="flex flex-wrap gap-2" >
    <button
                  type="button"
onClick = {() => handleLikeFeedback("cok_begendim")}
className = "inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-navy text-white text-xs font-semibold hover:bg-navy/90 transition"
    >
    <ThumbsUp className="w-3.5 h-3.5" />
        Bu kombini beğendim
            </button>

            < button
type = "button"
onClick = { handleAlternative }
disabled = { altLoading }
className = "inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-sand/50 text-navy border border-sand text-xs font-semibold hover:bg-sand/80 transition disabled:opacity-60"
    >
    <RefreshCw className={ `w-3.5 h-3.5 ${altLoading ? "animate-spin" : ""}` } />
                  Alternatif kombin oluştur
    </button>

    < button
type = "button"
onClick = { handleToggleFavorite }
className = {`inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border text-xs font-semibold transition ${outfit.favorite
        ? "bg-red-50 border-red-200 text-red-600"
        : "bg-white border-sand text-charcoal hover:bg-alabaster"
    }`}
                >
    <Heart className={ `w-3.5 h-3.5 ${outfit.favorite ? "fill-red-500" : ""}` } />
                  Favorilere ekle
    </button>

    < button
type = "button"
onClick = {() => onNavigate("wardrobe")}
className = "inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white border border-sand text-charcoal text-xs font-semibold hover:bg-alabaster transition"
    >
    <Shirt className="w-3.5 h-3.5" />
        Gardırobumda göster
            </button>

            < button
type = "button"
onClick = { handleShare }
className = "inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white border border-sand text-charcoal text-xs font-semibold hover:bg-alabaster transition"
    >
    <Share2 className="w-3.5 h-3.5" />
        Kombini paylaş
            </button>
            </div>

{/* Geri Bildirim */ }
<div className="pt-2 border-t border-sand/60" >
    <p className="text-[11px] font-medium text-charcoal/60 mb-2" >
        Kombin deneyimini değerlendir:
</p>
    < div className = "flex flex-wrap gap-1.5" >
    {
        FEEDBACK_OPTIONS.map((opt) => (
            <button
                      key= { opt.id }
                      type = "button"
                      onClick = {() => handleLikeFeedback(opt.id)}
className = "px-2.5 py-1 rounded-lg bg-alabaster hover:bg-sand/60 text-[11px] text-charcoal font-medium transition"
    >
{ opt.label }
    </button>
                  ))}
</div>
    </div>
    </section>
          ) : (
    <section className= "bg-white rounded-2xl border border-sand p-8 text-center space-y-4 shadow-sm" >
    <div className="w-14 h-14 rounded-2xl bg-alabaster flex items-center justify-center mx-auto" >
        <Shirt className="w-7 h-7 text-navy/50" />
            </div>
            < h2 className = "font-serif text-xl font-semibold text-navy" >
                Gardırobunu Oluşturmaya Başla
                    </h2>
                    < p className = "text-sm text-charcoal/70 max-w-md mx-auto leading-relaxed" >
                    { missingMessage ||
                        "Sana özel kombin önerebilmemiz için gardırobuna en az bir üst giyim, alt giyim ve ayakkabı eklemelisin."}
</p>
    < button
type = "button"
onClick = {() => onNavigate("wardrobe")}
className = "inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-navy text-white text-sm font-semibold hover:bg-navy/90 transition"
    >
    Gardırobuma Kıyafet Ekle
        </button>
        </section>
          )}
</div>
    </div>
    </div>
  );
}