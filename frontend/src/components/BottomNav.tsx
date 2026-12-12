"use client";

import React from "react";
import { CloudSun, Home, Layers, Shirt, User as UserIcon } from "lucide-react";

export type NavTab = "home" | "wardrobe" | "outfits" | "weather" | "profile";

interface BottomNavProps {
  activeTab: NavTab;
  onChange: (tab: NavTab) => void;
  unreadNotifications?: number;
}

const ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "home", label: "Ana Sayfa", icon: Home },
  { id: "wardrobe", label: "Gardırobum", icon: Shirt },
  { id: "outfits", label: "Kombinler", icon: Layers },
  { id: "weather", label: "Hava Durumu", icon: CloudSun },
  { id: "profile", label: "Profil", icon: UserIcon },
];

export default function BottomNav({
  activeTab,
  onChange,
  unreadNotifications = 0,
}: BottomNavProps) {
  return (
    <nav className="fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur-md border-t border-sand/60 shadow-sm md:top-0 md:bottom-auto md:border-t-0 md:border-b">
      <div className="max-w-5xl mx-auto px-2 md:px-6 h-16 flex items-center justify-between">
        <button
          type="button"
    onClick = {() => onChange("home")
}
className = "hidden md:flex items-center gap-2.5 cursor-pointer hover:opacity-80 transition text-left"
    >
    <div className="w-8 h-8 rounded-xl bg-navy text-ivory flex items-center justify-center font-serif font-bold text-sm" >
        AW
        </div>
        < div >
        <span className="font-serif font-semibold text-navy text-base tracking-tight" >
            Aerowear AI
                </span>
                </div>
                </button>

        <div className="w-full md:w-auto flex items-center justify-around md:gap-2">
          {ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onChange(item.id)}
                className={`relative flex flex-col md:flex-row items-center gap-1 md:gap-2 px-3 py-1.5 rounded-xl text-[11px] md:text-sm font-medium transition-all ${
                  active
                    ? "text-navy md:bg-navy md:text-white"
                    : "text-charcoal/60 hover:text-navy hover:bg-alabaster"
                }`}
              >
                <Icon className="w-5 h-5 md:w-4 md:h-4" />
                <span>{item.label}</span>
                {item.id === "home" && unreadNotifications > 0 && (
                  <span className="absolute top-0.5 right-2 md:static md:ml-1 inline-flex items-center justify-center min-w-[16px] h-4 px-1 text-[10px] font-bold rounded-full bg-navy text-white md:bg-sand md:text-navy">
                    {unreadNotifications}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
    </nav>
  );
}
