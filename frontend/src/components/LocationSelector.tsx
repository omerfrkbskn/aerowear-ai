"use client";

import React from "react";
import { MapPin } from "lucide-react";
import { getDistrictsForCity, TURKEY_LOCATIONS } from "@/lib/turkeyLocations";

interface LocationSelectorProps {
  city: string;
  district: string;
  onChange: (city: string, district: string) => void;
  compact?: boolean;
}

export default function LocationSelector({
  city,
  district,
  onChange,
  compact = false,
}: LocationSelectorProps) {
  const districts = getDistrictsForCity(city);

  return (
    <div className={`grid grid-cols-1 ${compact ? "sm:grid-cols-2 gap-2.5" : "sm:grid-cols-2 gap-3"}`}>
      <div>
        <label className="block text-xs font-medium text-charcoal/75 mb-1">
          İl
        </label>
        <div className="relative">
          <MapPin className="w-3.5 h-3.5 text-charcoal/40 absolute left-3 top-3 pointer-events-none" />
          <select
            value={city}
            onChange={(e) => {
              const nextCity = e.target.value;
              const nextDistricts = getDistrictsForCity(nextCity);
              onChange(nextCity, nextDistricts[0] || "Merkez");
            }}
            className="w-full pl-8 pr-3 py-2.5 rounded-xl bg-alabaster/80 border border-sand/70 text-sm text-charcoal focus:outline-none focus:border-navy transition"
          >
            {TURKEY_LOCATIONS.map((p) => (
              <option key={p.city} value={p.city}>
                {p.city}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label className="block text-xs font-medium text-charcoal/75 mb-1">
          İlçe
        </label>
        <select
          value={districts.includes(district) ? district : districts[0] || "Merkez"}
          onChange={(e) => onChange(city, e.target.value)}
          className="w-full px-3 py-2.5 rounded-xl bg-alabaster/80 border border-sand/70 text-sm text-charcoal focus:outline-none focus:border-navy transition"
        >
          {districts.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
