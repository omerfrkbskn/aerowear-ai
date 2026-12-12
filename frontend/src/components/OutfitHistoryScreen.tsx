"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Calendar, Heart, RotateCcw, Shirt, Trash2 } from "lucide-react";
import { apiFetch, resolveImageUrl } from "@/lib/api";
import { FEEDBACK_OPTIONS } from "@/lib/constants";
import { Outfit } from "@/types";

export default function OutfitHistoryScreen() {
  const [outfits, setOutfits] = useState<Outfit[]>([]);
  const [favoriteOnly, setFavoriteOnly] = useState(false);
  const [dateFilter, setDateFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState("");

  const showMsg = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3000);
  };

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (favoriteOnly) params.set("favorite_only", "true");
      if (dateFilter) params.set("date", dateFilter);
      const q = params.toString();
      const data = await apiFetch<Outfit[]>(`/api/outfits/history${q ? `?${q}` : ""}`);
      setOutfits(data);
    } finally {
      setLoading(false);
    }
  }, [favoriteOnly, dateFilter]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleFavorite = async (id: number) => {
    const updated = await apiFetch<Outfit>(`/api/outfits/${id}/favorite`, { method: "POST" });
    setOutfits((prev) => prev.map((o) => (o.id === id ? updated : o)));
  };

  const handleReuse = async (id: number) => {
    await apiFetch<Outfit>(`/api/outfits/${id}/reuse`, { method: "POST" });
    showMsg("Kombin bugün için tekrar seçildi!");
    loadHistory();
  };

  const handleDelete = async (id: number) => {
    await apiFetch(`/api/outfits/${id}`, { method: "DELETE" });
    setOutfits((prev) => prev.filter((o) => o.id !== id));
    showMsg("Kombin geçmişten silindi.");
  };

  const handleFeedback = async (id: number, rating: string) => {
    await apiFetch(`/api/outfits/${id}/feedback`, {
      method: "POST",
      body: JSON.stringify({ rating, feedback: "" }),
    });
    showMsg("Değerlendirmen kaydedildi.");
    loadHistory();
  };

  return (
    <div className="space-y-5">
      {toast && (
        <div className="fixed top-20 right-4 z-50 bg-navy text-white text-xs font-medium px-4 py-3 rounded-2xl shadow-lg">
          {toast}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-navy">
            Kombin Geçmişi &amp; Favoriler
          </h1>
          <p className="text-xs text-charcoal/70 mt-0.5">
            Geçmiş önerilerini incele, tekrar kullan veya değerlendir
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Calendar className="w-3.5 h-3.5 text-charcoal/40 absolute left-3 top-2.5" />
            <input
              type="date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="pl-8 pr-3 py-1.5 rounded-xl bg-white border border-sand text-xs"
            />
          </div>

          <button
            type="button"
            onClick={() => setFavoriteOnly((f) => !f)}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-medium ${
              favoriteOnly
                ? "bg-red-50 border-red-200 text-red-600"
                : "bg-white border-sand text-charcoal/75"
            }`}
          >
            <Heart className={`w-3.5 h-3.5 ${favoriteOnly ? "fill-red-500" : ""}`} />
            Favoriler
          </button>
        </div>
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-charcoal/60">
          Kombin geçmişi yükleniyor...
        </div>
      ) : outfits.length === 0 ? (
        <div className="bg-white rounded-3xl border border-sand/60 p-10 text-center text-sm text-charcoal/60">
          Henüz kayıtlı bir kombin bulunmuyor.
        </div>
      ) : (
        <div className="space-y-4">
          {outfits.map((outfit) => (
            <div
              key={outfit.id}
              className="bg-white rounded-3xl border border-sand/60 p-5 shadow-sm space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="text-xs font-bold text-navy bg-alabaster px-3 py-1 rounded-full">
                    {outfit.date}
                  </span>
                  <span className="text-xs text-charcoal/60">
                    Uyum: {Math.round(outfit.outfit_score)}/100
                  </span>
                  {outfit.source === "auto" && (
                    <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-pastel-blue/35 text-navy">
                      Otomatik Günlük
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => handleFavorite(outfit.id)}
                    className="p-2 rounded-xl hover:bg-alabaster"
                    title="Favori"
                  >
                    <Heart
                      className={`w-4 h-4 ${
                        outfit.favorite ? "fill-red-500 text-red-500" : "text-charcoal/50"
                      }`}
                    />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReuse(outfit.id)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-alabaster hover:bg-sand/50 text-xs font-medium text-navy"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Tekrar Kullan
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(outfit.id)}
                    className="p-2 rounded-xl hover:bg-red-50 text-charcoal/50 hover:text-red-600"
                    title="Sil"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5">
                {outfit.items.map((oi) => {
                  const img = resolveImageUrl(oi.clothing_item.image_url);
                  return (
                    <div
                      key={oi.id}
                      className="flex items-center gap-2 bg-alabaster/70 rounded-xl p-2 pr-3 border border-sand/40"
                    >
                      <div className="w-10 h-10 rounded-lg bg-white overflow-hidden flex items-center justify-center shrink-0">
                        {img ? (
                          <img
                            src={img}
                            alt={oi.clothing_item.name}
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <Shirt className="w-4 h-4 text-navy/35" />
                        )}
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-navy">
                          {oi.clothing_item.name}
                        </p>
                        <p className="text-[10px] text-charcoal/60 capitalize">
                          {oi.clothing_item.color}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>

              <p className="text-xs text-charcoal/80 leading-relaxed">{outfit.explanation}</p>

              <div className="flex flex-wrap items-center gap-1.5 pt-2 border-t border-sand/40">
                <span className="text-[11px] text-charcoal/55 mr-1">Değerlendir:</span>
                {FEEDBACK_OPTIONS.map((opt) => {
                  const selected = outfit.feedbacks.some((fb) => fb.rating === opt.id);
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => handleFeedback(outfit.id, opt.id)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition ${
                        selected
                          ? "bg-navy text-white"
                          : "bg-alabaster text-charcoal/70 hover:bg-pastel-blue/30"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
