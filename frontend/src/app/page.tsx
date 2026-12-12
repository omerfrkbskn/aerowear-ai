"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import AuthScreen from "@/components/AuthScreen";
import BottomNav, { NavTab } from "@/components/BottomNav";
import OnboardingWizard from "@/components/OnboardingWizard";
import OutfitHistoryScreen from "@/components/OutfitHistoryScreen";
import ProfileScreen from "@/components/ProfileScreen";
import TodayOutfitScreen from "@/components/TodayOutfitScreen";
import WardrobeScreen from "@/components/WardrobeScreen";
import WeatherScreen from "@/components/WeatherScreen";

export default function HomePage() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState<NavTab>("home");
  const [unreadNotifs, setUnreadNotifs] = useState(0);

  useEffect(() => {
    if (typeof window !== "undefined" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center">
        <div className="text-center space-y-2">
          <div className="w-10 h-10 rounded-2xl bg-navy text-ivory flex items-center justify-center font-serif font-bold mx-auto animate-pulse">
            AW
          </div>
          <p className="text-xs text-charcoal/60">Aerowear AI yükleniyor...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <AuthScreen />;
  }

  if (!user.onboarding_completed) {
    return <OnboardingWizard />;
  }

  return (
    <div className="min-h-screen bg-ivory pb-24 md:pb-12 md:pt-20">
      <BottomNav
        activeTab={activeTab}
        onChange={setActiveTab}
        unreadNotifications={unreadNotifs}
      />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 pt-5">
        {activeTab === "home" && (
          <TodayOutfitScreen
            onNavigate={setActiveTab}
            onNotificationsLoaded={setUnreadNotifs}
          />
        )}
        {activeTab === "wardrobe" && <WardrobeScreen />}
        {activeTab === "outfits" && <OutfitHistoryScreen />}
        {activeTab === "weather" && <WeatherScreen />}
        {activeTab === "profile" && <ProfileScreen />}
      </main>
    </div>
  );
}
