import React from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  Apple,
  Baby,
  Bell,
  CalendarHeart,
  FileText,
  Globe,
  HeartHandshake,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";
import { BrandLogo } from "../components/ui/Brand";

export default function LandingPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const toggleLang = () => {
    const next = i18n.language === "ta" ? "en" : "ta";
    i18n.changeLanguage(next);
    localStorage.setItem("momnme_lang", next);
  };

  return (
    <div className="min-h-screen" style={{ backgroundColor: "var(--bg)", color: "var(--ink)" }}>
      {/* Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b" style={{ borderColor: "var(--border)" }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <BrandLogo />
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium">
            <a href="#home" className="hover:text-[#00a8b5]">Home</a>
            <a href="#features" className="hover:text-[#00a8b5]">{t("landing.features")}</a>
            <a href="#nutrition-demo" className="hover:text-[#00a8b5]">Nutrition</a>
            <a href="#about" className="hover:text-[#00a8b5]">{t("landing.about")}</a>
            <a href="#contact" className="hover:text-[#00a8b5]">{t("landing.contact")}</a>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleLang}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-semibold hover:bg-[#eef7f6]"
              style={{ borderColor: "var(--border)" }}
            >
              <Globe className="w-3.5 h-3.5 text-[#00a8b5]" />
              {i18n.language === "ta" ? "EN" : "தமிழ்"}
            </button>
            <button onClick={() => navigate("/auth?mode=login")} className="btn-outline px-4 py-2 text-sm">
              {t("landing.login")}
            </button>
            <button onClick={() => navigate("/auth?mode=register")} className="btn-accent px-4 py-2 text-sm hidden sm:inline-flex">
              {t("landing.getStarted")}
            </button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section id="home" className="max-w-7xl mx-auto px-4 sm:px-6 pt-16 pb-14 lg:pt-24 lg:pb-20 grid lg:grid-cols-12 gap-10 items-center">
        <div className="lg:col-span-7 space-y-6">
          <div
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold"
            style={{ backgroundColor: "rgba(153, 225, 217, 0.35)", color: "var(--ink)" }}
          >
            <Sparkles className="w-3.5 h-3.5 text-[#00a8b5]" />
            {t("tagline")}
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-[1.12]">
            {t("landing.heroTitle")}
          </h1>
          <p className="text-base sm:text-lg max-w-2xl leading-relaxed" style={{ color: "var(--muted)" }}>
            {t("landing.heroSubtitle")}
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              onClick={() => navigate("/auth?mode=register")}
              className="btn-accent px-6 py-3.5 text-sm sm:text-base inline-flex items-center gap-2 shadow-sm"
            >
              {t("landing.getStarted")} <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => navigate("/auth?mode=login")}
              className="btn-outline px-6 py-3.5 text-sm sm:text-base"
            >
              {t("landing.login")}
            </button>
          </div>
          <div className="flex flex-wrap gap-5 pt-2 text-xs font-medium" style={{ color: "var(--muted)" }}>
            <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-[#16a34a]" /> English & தமிழ் + Voice</span>
            <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-[#16a34a]" /> Supabase RLS Security</span>
            <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-[#16a34a]" /> Indian Regional Nutrition</span>
          </div>
        </div>

        {/* Clean visual preview card */}
        <div className="lg:col-span-5">
          <div className="card-surface p-6 space-y-5" style={{ background: "linear-gradient(180deg, #ffffff 0%, #f1faf9 100%)" }}>
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--primary)" }}>
                  Live Connected Platform
                </div>
                <div className="text-lg font-bold mt-0.5">Unified Health Timeline</div>
              </div>
              <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-[#e6f7f8] text-[#007c86]">Week 20</span>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3.5 rounded-xl bg-white border" style={{ borderColor: "var(--border)" }}>
                <div className="text-xs" style={{ color: "var(--muted)" }}>Meal Adherence</div>
                <div className="text-2xl font-bold mt-1" style={{ color: "var(--primary)" }}>86%</div>
                <div className="text-[11px] mt-0.5" style={{ color: "var(--muted)" }}>Murungai keerai & ragi</div>
              </div>
              <div className="p-3.5 rounded-xl bg-white border" style={{ borderColor: "var(--border)" }}>
                <div className="text-xs" style={{ color: "var(--muted)" }}>Next Follow-up</div>
                <div className="text-sm font-bold mt-1.5">Anomaly Scan</div>
                <div className="text-[11px] mt-0.5 text-[#16a34a] font-medium">Reminder active</div>
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-white border space-y-2" style={{ borderColor: "var(--border)" }}>
              <div className="flex items-center gap-2 text-xs font-semibold">
                <Bell className="w-3.5 h-3.5 text-[#ff7f50]" />
                Interactive Food Reminder
              </div>
              <p className="text-xs" style={{ color: "var(--muted)" }}>
                Time for your iron-rich lunch (Keerai Poriyal). Did you eat it?
              </p>
              <div className="flex gap-2">
                <span className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-[#dcfce7] text-[#15803d]">Completed</span>
                <span className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-[#fee2e2] text-[#b91c1c]">Missed → 3 Choices</span>
                <span className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-slate-100 text-slate-600">Later</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Three Maternal Stages */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-3xl font-bold">{t("landing.stagesTitle")}</h2>
          <p className="mt-2 text-sm sm:text-base" style={{ color: "var(--muted)" }}>
            Switch stages seamlessly while keeping every prescription, report, and health record preserved.
          </p>
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          {[
            { icon: CalendarHeart, title: t("landing.beforeTitle"), desc: t("landing.beforeDesc"), tag: "Cycle & Wellness" },
            { icon: Stethoscope, title: t("landing.duringTitle"), desc: t("landing.duringDesc"), tag: "Week-by-Week Care" },
            { icon: Baby, title: t("landing.afterTitle"), desc: t("landing.afterDesc"), tag: "Mother + Baby" },
          ].map((s) => (
            <div key={s.title} className="card-surface p-6 space-y-3 hover:border-[#00a8b5] transition-colors">
              <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ backgroundColor: "rgba(153,225,217,0.35)" }}>
                <s.icon className="w-5 h-5" style={{ color: "var(--primary)" }} />
              </div>
              <div className="text-[11px] font-semibold uppercase tracking-wide" style={{ color: "var(--primary)" }}>{s.tag}</div>
              <h3 className="text-lg font-bold">{s.title}</h3>
              <p className="text-sm leading-relaxed" style={{ color: "var(--muted)" }}>{s.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Smart Nutrition 3-Choice Demo */}
      <section id="nutrition-demo" className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
        <div className="card-surface p-8 grid lg:grid-cols-2 gap-8 items-center">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--primary)" }}>
              <Apple className="w-4 h-4" /> Intelligent 3-Choice Food Replacement
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold">Miss a planned meal? Get 3 smart Indian alternatives.</h2>
            <p className="text-sm leading-relaxed" style={{ color: "var(--muted)" }}>
              When you miss an iron-rich food like spinach keerai, MomNMe! respects your dietary preference, allergies, dislikes, and city availability — presenting exactly 3 portion-compared choices and updating next week's plan automatically.
            </p>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            {[
              { label: "Choice 1 (Original)", name: "Spinach Keerai", val: "3.6 mg Iron", sub: "1 katori cooked" },
              { label: "Choice 2 (Alt)", name: "Murungai Keerai", val: "4.2 mg Iron", sub: "75g cooked" },
              { label: "Choice 3 (Alt)", name: "Channa Sundal", val: "3.4 mg Iron", sub: "1 cup cooked" },
            ].map((c, idx) => (
              <div
                key={c.name}
                className="p-4 rounded-xl border bg-[#f7fbfb]"
                style={{ borderColor: idx === 1 ? "var(--primary)" : "var(--border)" }}
              >
                <div className="text-[10px] font-semibold uppercase" style={{ color: idx === 1 ? "var(--primary)" : "var(--muted)" }}>{c.label}</div>
                <div className="font-bold text-sm mt-1">{c.name}</div>
                <div className="text-sm font-semibold mt-2" style={{ color: "var(--ink)" }}>{c.val}</div>
                <div className="text-xs" style={{ color: "var(--muted)" }}>{c.sub}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* AI, Partner & Privacy */}
      <section id="about" className="max-w-7xl mx-auto px-4 sm:px-6 py-12 grid md:grid-cols-3 gap-6">
        <div className="card-surface p-6 space-y-2.5">
          <Sparkles className="w-6 h-6 text-[#00a8b5]" />
          <h3 className="font-bold text-lg">Gemini AI Orchestrator</h3>
          <p className="text-sm" style={{ color: "var(--muted)" }}>
            Stage-aware answers in Tamil & English with voice input, reading only authorized user records and never overriding clinical warning rules.
          </p>
        </div>
        <div className="card-surface p-6 space-y-2.5">
          <HeartHandshake className="w-6 h-6 text-[#ff7f50]" />
          <h3 className="font-bold text-lg">Permission-Based Partner Access</h3>
          <p className="text-sm" style={{ color: "var(--muted)" }}>
            Invite your partner with a single-use code. No medical documents, mood logs, or private notes are shared without your explicit approval.
          </p>
        </div>
        <div className="card-surface p-6 space-y-2.5">
          <ShieldCheck className="w-6 h-6 text-[#16a34a]" />
          <h3 className="font-bold text-lg">{t("landing.privacyTitle")}</h3>
          <p className="text-sm" style={{ color: "var(--muted)" }}>
            {t("landing.privacyDesc")}
          </p>
        </div>
      </section>

      {/* Footer */}
      <footer id="contact" className="border-t bg-white mt-12" style={{ borderColor: "var(--border)" }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <BrandLogo />
          <p className="text-xs text-center sm:text-right max-w-lg" style={{ color: "var(--muted)" }}>
            {t("common.disclaimer")} {t("common.urgentCall")}
          </p>
        </div>
      </footer>
    </div>
  );
}
