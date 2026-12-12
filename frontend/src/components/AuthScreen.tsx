"use client";

import React, { useState } from "react";
import { ArrowRight, Lock, Mail, Sparkles, User as UserIcon } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { CitySearchResult } from "@/types";
import LocationSelector from "@/components/LocationSelector";

export default function AuthScreen({ onSuccess }: { onSuccess?: () => void }) {
  const { login, register, continueAsGuest } = useAuth();
  const [mode, setMode] = useState<"login" | "register" | "reset">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [city, setCity] = useState("İstanbul");
  const [district, setDistrict] = useState("Kadıköy");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetStep, setResetStep] = useState<1 | 2>(1);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleGuest = async () => {
    setError("");
    setSubmitting(true);
    try {
      await continueAsGuest();
      onSuccess?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Misafir oturumu başlatılamadı.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
        onSuccess?.();
      } else if (mode === "register") {
        const resolved = await apiFetch<CitySearchResult>(
          `/api/weather/resolve-location?city=${encodeURIComponent(city)}&district=${encodeURIComponent(district)}`
        );
        await register({
          name,
          email,
          password,
          city,
          district,
          latitude: resolved.latitude,
          longitude: resolved.longitude,
          timezone: resolved.timezone,
        });
        onSuccess?.();
      } else if (mode === "reset") {
        if (resetStep === 1) {
          const res = await apiFetch<{ message: string; reset_token_preview?: string }>(
            "/api/auth/password-reset-request",
            {
              method: "POST",
              body: JSON.stringify({ email }),
            }
          );
          setInfo(
            res.reset_token_preview
              ? `${res.message} Kod: ${res.reset_token_preview}`
              : res.message
          );
          if (res.reset_token_preview) setResetToken(res.reset_token_preview);
          setResetStep(2);
        } else {
          await apiFetch("/api/auth/password-reset", {
            method: "POST",
            body: JSON.stringify({ token: resetToken, new_password: newPassword }),
          });
          setInfo("Şifreniz güncellendi. Şimdi giriş yapabilirsiniz.");
          setMode("login");
          setResetStep(1);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "İşlem sırasında bir hata oluştu.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-ivory flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md bg-white/95 backdrop-blur rounded-2xl shadow-sm border border-sand/60 p-7 sm:p-9">
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-navy text-ivory mb-3 shadow-sm">
            <Sparkles className="w-6 h-6" />
          </div>
          <h1 className="font-serif text-3xl font-semibold text-navy tracking-tight">
            Aerowear AI
          </h1>
          <p className="text-sm text-charcoal/70 mt-1">
            &ldquo;Hava nasıl olursa olsun, tarzın hazır.&rdquo;
          </p>
        </div>

        <button
          type="button"
          onClick={handleGuest}
          disabled={submitting}
          className="w-full mb-5 py-3 px-4 rounded-xl bg-sand/50 hover:bg-sand/80 text-navy text-sm font-semibold transition flex items-center justify-center gap-2 border border-sand"
        >
          Misafir Olarak Devam Et
          <ArrowRight className="w-4 h-4" />
        </button>

        <div className="flex bg-alabaster rounded-xl p-1 mb-5">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError("");
              setInfo("");
            }}
            className={`flex-1 py-2 text-sm font-medium rounded-lg transition ${
              mode === "login" ? "bg-white text-navy shadow-sm" : "text-charcoal/60"
            }`}
          >
            Giriş Yap
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError("");
              setInfo("");
            }}
            className={`flex-1 py-2 text-sm font-medium rounded-lg transition ${
              mode === "register" ? "bg-white text-navy shadow-sm" : "text-charcoal/60"
            }`}
          >
            Kayıt Ol
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs text-red-700">
            {error}
          </div>
        )}
        {info && (
          <div className="mb-4 rounded-xl bg-pastel-blue/30 border border-navy/20 px-3.5 py-2.5 text-xs text-navy break-all">
            {info}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1.5">
                Ad Soyad
              </label>
              <div className="relative">
                <UserIcon className="w-4 h-4 text-charcoal/40 absolute left-3.5 top-3" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Örn. Elif Yılmaz"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-charcoal/80 mb-1.5">
              E-posta
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-charcoal/40 absolute left-3.5 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="ornek@eposta.com"
                className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
              />
            </div>
          </div>

          {mode !== "reset" && (
            <div>
              <label className="block text-xs font-medium text-charcoal/80 mb-1.5">
                Şifre
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-charcoal/40 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="En az 6 karakter"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
                />
              </div>
            </div>
          )}

          {mode === "register" && (
            <LocationSelector
              city={city}
              district={district}
              onChange={(c, d) => {
                setCity(c);
                setDistrict(d);
              }}
              compact
            />
          )}

          {mode === "reset" && resetStep === 2 && (
            <>
              <div>
                <label className="block text-xs font-medium text-charcoal/80 mb-1.5">
                  Sıfırlama Kodu
                </label>
                <input
                  type="text"
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-charcoal/80 mb-1.5">
                  Yeni Şifre
                </label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-alabaster/70 border border-sand/70 text-sm focus:outline-none focus:border-navy"
                />
              </div>
            </>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-xl bg-navy text-white text-sm font-semibold hover:bg-navy/90 transition disabled:opacity-60"
          >
            {submitting
              ? "Lütfen bekleyin..."
              : mode === "login"
              ? "Giriş Yap"
              : mode === "register"
              ? "Hesap Oluştur"
              : resetStep === 1
              ? "Sıfırlama Kodu Gönder"
              : "Şifremi Güncelle"}
          </button>
        </form>

        <div className="mt-5 text-center">
          {mode !== "reset" ? (
            <button
              type="button"
              onClick={() => {
                setMode("reset");
                setError("");
                setInfo("");
              }}
              className="text-xs text-charcoal/60 hover:text-navy underline"
            >
              Şifremi unuttum
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setResetStep(1);
                setError("");
                setInfo("");
              }}
              className="text-xs text-charcoal/60 hover:text-navy underline"
            >
              Giriş ekranına dön
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
