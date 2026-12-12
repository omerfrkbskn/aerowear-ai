"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Heart, Plus, Search, Shirt } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { CATEGORIES, COLORS, SEASONS } from "@/lib/constants";
import { ClothingItem } from "@/types";
import AddClothingModal from "@/components/AddClothingModal";
import ClothingCard from "@/components/ClothingCard";

export default function WardrobeScreen() {
  const [items, setItems] = useState<ClothingItem[]>([]);
  const [category, setCategory] = useState("");
  const [season, setSeason] = useState("");
  const [colorSearch, setColorSearch] = useState("");
  const [favoriteOnly, setFavoriteOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<ClothingItem | null>(null);

  const loadWardrobe = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (category) params.set("category", category);
      if (season) params.set("season", season);
      if (colorSearch.trim()) params.set("color", colorSearch.trim());
      if (favoriteOnly) params.set("favorite_only", "true");
      const query = params.toString();
      const data = await apiFetch<ClothingItem[]>(
        `/api/wardrobe${query ? `?${query}` : ""}`
      );
      setItems(data);
    } finally {
      setLoading(false);
    }
  }, [category, season, colorSearch, favoriteOnly]);

  useEffect(() => {
    loadWardrobe();
  }, [loadWardrobe]);

  const handleToggleFavorite = async (id: number) => {
    const updated = await apiFetch<ClothingItem>(`/api/wardrobe/${id}/favorite`, {
      method: "POST",
    });
    setItems((prev) => prev.map((i) => (i.id === id ? updated : i)));
  };

  const handleToggleActive = async (id: number) => {
    const updated = await apiFetch<ClothingItem>(`/api/wardrobe/${id}/toggle-active`, {
      method: "POST",
    });
    setItems((prev) => prev.map((i) => (i.id === id ? updated : i)));
  };

  const handleDelete = async (id: number) => {
    await apiFetch(`/api/wardrobe/${id}`, { method: "DELETE" });
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-widest text-charcoal/50">
            Kişisel Koleksiyon
          </span>
          <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-charcoal">
            Dijital Gardırobum
          </h1>
          <p className="text-xs text-charcoal/65 mt-0.5">
            Toplam {items.length} parça listeleniyor
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setEditingItem(null);
            setModalOpen(true);
          }}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-navy text-white text-xs sm:text-sm font-semibold hover:bg-navy/90 transition shadow-sm"
        >
          <Plus className="w-4 h-4" />
          Yeni Kıyafet Ekle
        </button>
      </div>

      {/* Kaydırılabilir Filtre Çipleri */}
      <div className="bg-white/95 rounded-2xl border border-sand/60 p-4 space-y-3 shadow-sm">
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          <button
            type="button"
            onClick={() => setCategory("")}
            className={`shrink-0 px-3.5 py-1.5 rounded-full text-xs font-medium transition ${
              category === ""
                ? "bg-navy text-white shadow-sm"
                : "bg-alabaster text-charcoal/70 hover:bg-sand/40"
            }`}
          >
            Tümü
          </button>
          {CATEGORIES.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setCategory(c.id)}
              className={`shrink-0 px-3.5 py-1.5 rounded-full text-xs font-medium transition ${
                category === c.id
                  ? "bg-navy text-white shadow-sm"
                  : "bg-alabaster text-charcoal/70 hover:bg-sand/40"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>

        {/* Hızlı Renk Çipleri */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          <button
            type="button"
            onClick={() => setColorSearch("")}
            className={`shrink-0 px-2.5 py-1 rounded-full text-[11px] font-medium border transition ${
              colorSearch === ""
                ? "border-navy bg-navy/10 text-navy"
                : "border-sand/60 bg-ivory text-charcoal/65"
            }`}
          >
            Tüm Renkler
          </button>
          {COLORS.slice(0, 8).map((clr) => (
            <button
              key={clr}
              type="button"
              onClick={() => setColorSearch(clr.toLowerCase())}
              className={`shrink-0 px-2.5 py-1 rounded-full text-[11px] font-medium border transition ${
                colorSearch.toLowerCase() === clr.toLowerCase()
                  ? "border-navy bg-navy/10 text-navy"
                  : "border-sand/60 bg-ivory text-charcoal/65 hover:border-navy/30"
              }`}
            >
              {clr}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          <div className="relative">
            <Search className="w-4 h-4 text-charcoal/40 absolute left-3 top-2.5" />
            <input
              type="text"
              value={colorSearch}
              onChange={(e) => setColorSearch(e.target.value)}
              placeholder="Renge göre ara..."
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-alabaster/70 border border-sand/60 text-xs focus:outline-none focus:border-navy"
            />
          </div>

          <select
            value={season}
            onChange={(e) => setSeason(e.target.value)}
            className="px-3 py-2 rounded-xl bg-alabaster/70 border border-sand/60 text-xs"
          >
            <option value="">Tüm Mevsimler</option>
            {SEASONS.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setFavoriteOnly((f) => !f)}
            className={`inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl border text-xs font-medium transition ${
              favoriteOnly
                ? "bg-red-50 border-red-200 text-red-600"
                : "bg-alabaster/70 border-sand/60 text-charcoal/75 hover:bg-sand/30"
            }`}
          >
            <Heart className={`w-3.5 h-3.5 ${favoriteOnly ? "fill-red-500" : ""}`} />
            Sadece Favoriler
          </button>
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3.5">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
            <div
              key={n}
              className="bg-white rounded-2xl border border-sand/60 overflow-hidden animate-pulse"
            >
              <div className="aspect-[4/3] bg-alabaster" />
              <div className="p-3.5 space-y-2">
                <div className="h-3 w-20 bg-alabaster rounded" />
                <div className="h-4 w-32 bg-alabaster rounded" />
                <div className="h-3 w-24 bg-alabaster rounded" />
              </div>
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="bg-white/95 rounded-2xl border border-sand/60 p-12 text-center space-y-3 shadow-sm">
          <div className="w-14 h-14 rounded-2xl bg-alabaster flex items-center justify-center mx-auto">
            <Shirt className="w-7 h-7 text-navy/40" />
          </div>
          <p className="text-base font-serif font-semibold text-navy">
            Dijital Dolabın Henüz Boş
          </p>
          <p className="text-xs text-charcoal/60 max-w-sm mx-auto leading-relaxed">
            Bu kriterlere uygun kıyafet bulunamadı. Fotoğraf yükleyerek yapay zekânın
            kıyafetini otomatik tanımasını sağlayabilirsin.
          </p>
          <button
            type="button"
            onClick={() => {
              setEditingItem(null);
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-navy text-white text-xs font-semibold hover:bg-navy/90 transition"
          >
            <Plus className="w-4 h-4" />
            İlk Kıyafetini Ekle
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3.5">
          {items.map((item) => (
            <ClothingCard
              key={item.id}
              item={item}
              onToggleFavorite={handleToggleFavorite}
              onToggleActive={handleToggleActive}
              onEdit={(it) => {
                setEditingItem(it);
                setModalOpen(true);
              }}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      <AddClothingModal
        open={modalOpen}
        editingItem={editingItem}
        onClose={() => setModalOpen(false)}
        onSaved={loadWardrobe}
      />
    </div>
  );
}
