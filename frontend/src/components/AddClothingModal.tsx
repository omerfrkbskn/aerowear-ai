"use client";

import React, { useEffect, useState } from "react";
import { Camera, CheckCircle2, Loader2, Sparkles, Upload, X } from "lucide-react";
import { apiFetch, resolveImageUrl } from "@/lib/api";
import {
  CATEGORIES,
  COLORS,
  FABRICS,
  SEASONS,
  STYLES,
  SUBCATEGORIES,
  THICKNESS_OPTIONS,
} from "@/lib/constants";
import { ClothingItem } from "@/types";

interface AddClothingModalProps {
  open: boolean;
  editingItem?: ClothingItem | null;
  onClose: () => void;
  onSaved: () => void;
}

interface ImageAnalyzeResponse {
  image_url: string;
  name: string;
  category: string;
  subcategory: string;
  color: string;
  season: string;
  fabric: string;
  thickness: string;
  warmth_level: number;
  rain_resistant: boolean;
  wind_resistance?: string;
  style: string;
  confidence: string;
  analysis_source: string;
}

function capitalizeTr(s: string): string {
  if (!s) return s;
  return s.charAt(0).toLocaleUpperCase("tr-TR") + s.slice(1);
}

export default function AddClothingModal({
  open,
  editingItem,
  onClose,
  onSaved,
}: AddClothingModalProps) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("ust_giyim");
  const [subcategory, setSubcategory] = useState("Tişört");
  const [color, setColor] = useState("Siyah");
  const [season, setSeason] = useState("tüm_mevsimler");
  const [fabric, setFabric] = useState("Pamuk");
  const [thickness, setThickness] = useState("orta");
  const [warmthLevel, setWarmthLevel] = useState(3);
  const [rainResistant, setRainResistant] = useState(false);
  const [style, setStyle] = useState("günlük");
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzedBadge, setAnalyzedBadge] = useState<string>("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (editingItem) {
      setName(editingItem.name);
      setCategory(editingItem.category);
      setSubcategory(capitalizeTr(editingItem.subcategory));
      setColor(capitalizeTr(editingItem.color));
      setSeason(editingItem.season);
      setFabric(capitalizeTr(editingItem.fabric));
      setThickness(editingItem.thickness);
      setWarmthLevel(editingItem.warmth_level);
      setRainResistant(editingItem.rain_resistant);
      setStyle(editingItem.style);
      setImageUrl(editingItem.image_url || null);
      setAnalyzedBadge("");
    } else {
      setName("");
      setCategory("ust_giyim");
      setSubcategory("Tişört");
      setColor("Siyah");
      setSeason("tüm_mevsimler");
      setFabric("Pamuk");
      setThickness("orta");
      setWarmthLevel(3);
      setRainResistant(false);
      setStyle("günlük");
      setImageUrl(null);
      setAnalyzedBadge("");
    }
    setError("");
  }, [editingItem, open]);

  if (!open) return null;

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setAnalyzing(true);
    setAnalyzedBadge("");
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await apiFetch<ImageAnalyzeResponse>("/api/wardrobe/analyze-image", {
        method: "POST",
        body: formData,
      });
      setImageUrl(res.image_url);
      if (!editingItem) {
        setName(res.name);
        setCategory(res.category);
        setSubcategory(capitalizeTr(res.subcategory));
        setColor(capitalizeTr(res.color));
        setSeason(res.season);
        setFabric(capitalizeTr(res.fabric));
        setThickness(res.thickness);
        setWarmthLevel(res.warmth_level);
        setRainResistant(res.rain_resistant);
        setStyle(res.style);
        setAnalyzedBadge(
          res.analysis_source === "local"
            ? "Görsel analiz edildi ve form ön dolduruldu — kaydetmeden önce düzenleyebilirsin."
            : "Yapay zekâ görseli analiz etti ve form alanlarını doldurdu — kaydetmeden önce düzenleyebilirsin."
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Görsel yüklenemedi.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    const payload = {
      name: name.trim(),
      category,
      subcategory: subcategory.toLowerCase(),
      color: color.toLowerCase(),
      season,
      fabric: fabric.toLowerCase(),
      thickness,
      warmth_level: warmthLevel,
      rain_resistant: rainResistant,
      style,
      image_url: imageUrl,
      wind_resistance: editingItem?.wind_resistance ?? null,
    };
    try {
      if (editingItem) {
        await apiFetch(`/api/wardrobe/${editingItem.id}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch("/api/wardrobe", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  };

  const subOptions = SUBCATEGORIES[category] || ["Diğer"];
  const normalizedSubOptions = subOptions.includes(subcategory)
    ? subOptions
    : [subcategory, ...subOptions];
  const normalizedColors = COLORS.includes(color) ? COLORS : [color, ...COLORS];
  const normalizedFabrics = FABRICS.includes(fabric) ? FABRICS : [fabric, ...FABRICS];

  return (
    <div className="fixed inset-0 z-50 bg-charcoal/45 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4">
      <div className="w-full sm:max-w-lg bg-white rounded-t-3xl sm:rounded-2xl shadow-2xl max-h-[92vh] overflow-y-auto p-6">
        <div className="flex items-center justify-between mb-5">
          <div>
            <h2 className="font-serif text-xl font-semibold text-navy">
              {editingItem ? "Kıyafeti Düzenle" : "Gardıroba Kıyafet Ekle"}
            </h2>
            <p className="text-xs text-charcoal/60 mt-0.5">
              Fotoğraf yükle, yapay zekâ alanları senin için doldursun
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-full hover:bg-alabaster text-charcoal/60 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700">
            {error}
          </div>
        )}

        {/* Fotoğraf Yükleme / Kamera */}
        <div className="mb-5 p-4 rounded-2xl bg-alabaster/80 border border-dashed border-sand">
          <div className="flex items-center gap-4">
            <div className="w-20 h-20 rounded-xl bg-white border border-sand/70 flex items-center justify-center overflow-hidden shrink-0 relative">
              {analyzing ? (
                <div className="flex flex-col items-center gap-1 text-navy">
                  <Loader2 className="w-6 h-6 animate-spin" />
                </div>
              ) : imageUrl ? (
                <img
                  src={resolveImageUrl(imageUrl) || ""}
                  alt="Önizleme"
                  className="w-full h-full object-cover"
                />
              ) : (
                <Sparkles className="w-6 h-6 text-navy/40" />
              )}
            </div>
            <div className="flex-1 space-y-2">
              <p className="text-xs font-semibold text-navy">
                {analyzing
                  ? "Kıyafet analiz ediliyor..."
                  : "Fotoğraf seçerek otomatik tanı"}
              </p>
              <div className="flex flex-wrap gap-2">
                <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white border border-sand text-xs font-medium text-navy hover:bg-ivory transition">
                  <Upload className="w-3.5 h-3.5" />
                  Galeriden Seç
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    className="hidden"
                    onChange={handleFileUpload}
                  />
                </label>
                <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white border border-sand text-xs font-medium text-navy hover:bg-ivory transition">
                  <Camera className="w-3.5 h-3.5" />
                  Kamerayla Çek
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    className="hidden"
                    onChange={handleFileUpload}
                  />
                </label>
              </div>
            </div>
          </div>

          {analyzedBadge && (
            <div className="mt-3 flex items-start gap-2 rounded-xl bg-emerald-50 border border-emerald-200/80 px-3 py-2 text-[11px] text-emerald-800">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-emerald-600" />
              <span>{analyzedBadge}</span>
            </div>
          )}

          <p className="mt-3 text-[11px] leading-relaxed text-charcoal/60">
            Gizlilik notu: Fotoğraflarınız analiz için (anahtar tanımlıysa) OpenAI/Gemini
            servislerine gönderilebilir; anahtar tanımlı değilse yalnızca cihazınızda yerel
            olarak işlenir.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-charcoal/80 mb-1">
              Kıyafet İsmi
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Örn. Lacivert Oversize Sweatshirt"
              className="w-full px-3.5 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Kategori
              </label>
              <select
                value={category}
                onChange={(e) => {
                  const newCat = e.target.value;
                  setCategory(newCat);
                  setSubcategory((SUBCATEGORIES[newCat] || ["Diğer"])[0]);
                }}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {CATEGORIES.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Alt Tür
              </label>
              <select
                value={subcategory}
                onChange={(e) => setSubcategory(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {normalizedSubOptions.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Renk
              </label>
              <select
                value={color}
                onChange={(e) => setColor(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {normalizedColors.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Mevsim
              </label>
              <select
                value={season}
                onChange={(e) => setSeason(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {SEASONS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Kumaş
              </label>
              <select
                value={fabric}
                onChange={(e) => setFabric(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {normalizedFabrics.map((f) => (
                  <option key={f} value={f}>
                    {f}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Kalınlık
              </label>
              <select
                value={thickness}
                onChange={(e) => setThickness(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {THICKNESS_OPTIONS.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1">
                Stil
              </label>
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm"
              >
                {STYLES.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <div className="flex justify-between text-xs font-medium text-charcoal/80 mb-1">
              <span>Isı Koruma Seviyesi</span>
              <span className="text-navy font-semibold">{warmthLevel} / 5</span>
            </div>
            <input
              type="range"
              min={1}
              max={5}
              value={warmthLevel}
              onChange={(e) => setWarmthLevel(Number(e.target.value))}
              className="w-full accent-navy"
            />
          </div>

          <label className="flex items-center gap-2.5 text-xs font-medium text-charcoal cursor-pointer">
            <input
              type="checkbox"
              checked={rainResistant}
              onChange={(e) => setRainResistant(e.target.checked)}
              className="w-4 h-4 accent-navy rounded"
            />
            Yağmura dayanıklı / su geçirmez
          </label>

          <button
            type="submit"
            disabled={saving || analyzing}
            className="w-full py-3.5 rounded-2xl bg-navy text-white text-sm font-semibold hover:bg-navy/90 transition disabled:opacity-60"
          >
            {saving
              ? "Kaydediliyor..."
              : editingItem
              ? "Değişiklikleri Kaydet"
              : "Gardıroba Kaydet"}
          </button>
        </form>
      </div>
    </div>
  );
}
