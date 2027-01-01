import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Lock, Mail, User, ShieldCheck } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import { isSupabaseConfigured } from "../lib/supabase";
import { BrandLogo } from "../components/ui/Brand";

export default function AuthPage() {
  const { t, i18n } = useTranslation();
  const [params] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">(params.get("mode") === "register" ? "register" : "login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"mother" | "partner">("mother");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        const u = await login(email, password);
        if (u.role === "partner") navigate("/app/family");
        else navigate(u.onboarding_completed ? "/app/overview" : "/onboarding");
      } else {
        const u = await register({
          email,
          password,
          full_name: fullName,
          role,
          preferred_language: (i18n.language === "ta" ? "ta" : "en") as "en" | "ta",
        });
        if (u.role === "partner") navigate("/app/family");
        else navigate("/onboarding");
      }
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgot = async () => {
    if (!email) {
      setError("Enter your email first to request password reset.");
      return;
    }
    setError("");
    const res = await apiFetch<{ message: string }>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    setInfo(res.message);
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4" style={{ backgroundColor: "var(--bg)" }}>
      <div className="w-full max-w-md card-surface p-7 space-y-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <button onClick={() => navigate("/")} aria-label="Go home">
            <BrandLogo />
          </button>
          <h1 className="text-xl font-bold mt-2">{t("auth.welcome")}</h1>
        </div>

        <div className="grid grid-cols-2 p-1 rounded-xl bg-[#eef7f6]">
          {(["login", "register"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => {
                setMode(tab);
                setError("");
                setInfo("");
              }}
              className={`py-2 rounded-lg text-sm font-semibold transition-colors ${
                mode === tab ? "bg-white shadow-sm text-[#0f2c33]" : "text-[#6b8185]"
              }`}
            >
              {tab === "login" ? t("auth.loginTab") : t("auth.registerTab")}
            </button>
          ))}
        </div>

        {error && (
          <div className="p-3 rounded-xl text-xs font-medium bg-[#fee2e2] text-[#b91c1c]">{error}</div>
        )}
        {info && (
          <div className="p-3 rounded-xl text-xs font-medium bg-[#e6f7f8] text-[#007c86]">{info}</div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label className="block text-xs font-semibold mb-1">{t("auth.fullName")}</label>
                <div className="relative">
                  <User className="w-4 h-4 absolute left-3 top-3 text-[#6b8185]" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Priya Lakshmi"
                    className="w-full pl-9 pr-3 py-2.5 rounded-xl border text-sm bg-white"
                    style={{ borderColor: "var(--border)" }}
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">{t("auth.role")}</label>
                <div className="grid grid-cols-2 gap-2">
                  {(["mother", "partner"] as const).map((r) => (
                    <button
                      type="button"
                      key={r}
                      onClick={() => setRole(r)}
                      className={`py-2 rounded-xl border text-xs font-semibold ${
                        role === r ? "border-[#00a8b5] bg-[#e6f7f8] text-[#007c86]" : "border-[#e4eeee] text-[#6b8185]"
                      }`}
                    >
                      {r === "mother" ? t("auth.mother") : t("auth.partner")}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          <div>
            <label className="block text-xs font-semibold mb-1">{t("auth.email")}</label>
            <div className="relative">
              <Mail className="w-4 h-4 absolute left-3 top-3 text-[#6b8185]" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full pl-9 pr-3 py-2.5 rounded-xl border text-sm bg-white"
                style={{ borderColor: "var(--border)" }}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">{t("auth.password")}</label>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3 top-3 text-[#6b8185]" />
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-9 pr-3 py-2.5 rounded-xl border text-sm bg-white"
                style={{ borderColor: "var(--border)" }}
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3 text-sm">
            {submitting ? t("common.loading") : mode === "login" ? t("auth.signInBtn") : t("auth.registerBtn")}
          </button>
        </form>

        <div className="flex items-center justify-between text-xs">
          <button type="button" onClick={handleForgot} className="text-[#00a8b5] hover:underline font-medium">
            {t("auth.forgot")}
          </button>
          <span className="inline-flex items-center gap-1 text-[#6b8185]">
            <ShieldCheck className="w-3.5 h-3.5 text-[#16a34a]" />
            {isSupabaseConfigured ? "Supabase Auth Active" : "Local Secure Dev Auth"}
          </span>
        </div>

        <p className="text-[11px] text-center" style={{ color: "var(--muted)" }}>
          {t("auth.googleNote")}
        </p>
      </div>
    </div>
  );
}
