"use client";

import React from "react";
import { CloudRain, Edit2, Eye, EyeOff, Heart, Shirt, Trash2 } from "lucide-react";
import { resolveImageUrl } from "@/lib/api";
import { getCategoryLabel, getColorSwatchHex } from "@/lib/constants";
import { ClothingItem } from "@/types";

interface ClothingCardProps {
  item: ClothingItem;
  onToggleFavorite: (id: number) => void;
  onToggleActive: (id: number) => void;
  onEdit: (item: ClothingItem) => void;
  onDelete: (id: number) => void;
}

export default function ClothingCard({
  item,
  onToggleFavorite,
  onToggleActive,
  onEdit,
  onDelete,
}: ClothingCardProps) {
  const imgUrl = resolveImageUrl(item.image_url);

  return (
    <div
      className={`group bg-white rounded-2xl border border-sand/60 shadow-sm overflow-hidden transition-all hover:shadow-md ${
        !item.active ? "opacity-60" : ""
      }`}
    >
      <div className="relative aspect-[4/3] bg-alabaster flex items-center justify-center overflow-hidden">
        {imgUrl ? (
          <img src={imgUrl} alt={item.name} className="w-full h-full object-cover" />
        ) : (
          <div className="flex flex-col items-center justify-center text-charcoal/35">
            <Shirt className="w-10 h-10 mb-1" />
            <span className="text-[11px] font-medium">{item.subcategory}</span>
          </div>
        )}

        <button
          type="button"
          onClick={() => onToggleFavorite(item.id)}
          title="Favorilere ekle/çıkar"
          className="absolute top-2.5 right-2.5 w-8 h-8 rounded-full bg-white/90 backdrop-blur flex items-center justify-center shadow-sm hover:scale-105 transition"
        >
          <Heart
            className={`w-4 h-4 ${
              item.favorite ? "fill-red-500 text-red-500" : "text-charcoal/50"
            }`}
          />
        </button>

        {item.rain_resistant && (
          <span
            title="Yağmura dayanıklı"
            className="absolute top-2.5 left-2.5 px-2 py-1 rounded-full bg-navy/85 text-white text-[10px] font-medium flex items-center gap-1"
          >
            <CloudRain className="w-3 h-3" />
            Su Geçirmez
          </span>
        )}
      </div>

      <div className="p-3.5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <p className="text-[11px] uppercase tracking-wider text-charcoal/50 font-semibold">
              {getCategoryLabel(item.category)} · {item.subcategory}
            </p>
            <h3 className="text-sm font-semibold text-navy line-clamp-1 mt-0.5">
              {item.name}
            </h3>
          </div>
          <span
            className="w-4 h-4 rounded-full border border-charcoal/20 shrink-0 mt-1"
            style={{ backgroundColor: getColorSwatchHex(item.color) }}
            title={item.color}
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5 mt-2.5 text-[11px] text-charcoal/70">
          <span className="px-2 py-0.5 rounded-md bg-alabaster">{item.color}</span>
          <span className="px-2 py-0.5 rounded-md bg-alabaster">Isı: {item.warmth_level}/5</span>
          <span className="px-2 py-0.5 rounded-md bg-alabaster capitalize">{item.style}</span>
        </div>

        <div className="flex items-center justify-between pt-3 mt-3 border-t border-sand/40">
          <button
            type="button"
            onClick={() => onToggleActive(item.id)}
            className="text-xs text-charcoal/65 hover:text-navy flex items-center gap-1"
          >
            {item.active ? (
              <>
                <Eye className="w-3.5 h-3.5" /> Aktif
              </>
            ) : (
              <>
                <EyeOff className="w-3.5 h-3.5" /> Pasif
              </>
            )}
          </button>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => onEdit(item)}
              className="p-1.5 rounded-lg hover:bg-alabaster text-charcoal/70 hover:text-navy"
              title="Düzenle"
            >
              <Edit2 className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => onDelete(item.id)}
              className="p-1.5 rounded-lg hover:bg-red-50 text-charcoal/70 hover:text-red-600"
              title="Sil"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
