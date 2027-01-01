import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  HeartPulse,
  Apple,
  Stethoscope,
  Sparkles,
  Users,
  Bell,
  Globe,
  Menu,
  X,
  LogOut,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import { BrandLogo, StagePill } from "../components/ui/Brand";

export default function AppLayout() {
  const { t, i18n } = useTranslation();
  const { user, logout, setLanguage } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: notifData } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<{ notifications: any[] }>("/notifications"),
    refetchInterval: 30000,
    enabled: Boolean(user),
  });
  const unread = (notifData?.notifications || []).filter((n) => !n.is_read).length;

  const navItems = [
    { to: "/app/overview", label: t("nav.overview"), icon: LayoutDashboard },
    { to: "/app/health", label: t("nav.myHealth"), icon: HeartPulse },
    { to: "/app/nutrition", label: t("nav.nutrition"), icon: Apple },
    { to: "/app/support", label: t("nav.healthSupport"), icon: Stethoscope },
    { to: "/app/assistant", label: t("nav.aiAssistant"), icon: Sparkles },
    { to: "/app/family", label: t("nav.familyAccount"), icon: Users },
  ];

  const toggleLang = () => setLanguage(i18n.language === "ta" ? "en" : "ta");

  return (
    <div className="min-h-screen flex" style={{ backgroundColor: "var(--bg)" }}>
      {/* Desktop Sidebar — Exactly 6 Main Navigation Sections */}
      <aside
        className="hidden lg:flex lg:flex-col w-64 shrink-0 border-r bg-white sticky top-0 h-screen"
        style={{ borderColor: "var(--border)" }}
      >
        <div className="p-5 border-b" style={{ borderColor: "var(--border)" }}>
          <button onClick={() => navigate("/app/overview")} className="text-left">
            <BrandLogo />
          </button>
        </div>
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? "text-white shadow-sm"
                    : "text-[#0f2c33] hover:bg-[#eef7f6]"
                }`
              }
              style={({ isActive }) => (isActive ? { backgroundColor: "var(--primary)" } : undefined)}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t space-y-3" style={{ borderColor: "var(--border)" }}>
          {user && user.role === "mother" && <StagePill stage={user.current_stage} />}
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-sm font-semibold truncate">{user?.full_name || "MomNMe User"}</div>
              <div className="text-xs truncate" style={{ color: "var(--muted)" }}>
                {user?.email}
              </div>
            </div>
            <button
              onClick={() => {
                logout();
                navigate("/");
              }}
              title={t("auth.logout")}
              className="p-2 rounded-lg hover:bg-[#fee2e2] text-[#6b8185] hover:text-[#dc2626] transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/30" onClick={() => setMobileOpen(false)} />
          <div className="relative w-72 bg-white h-full p-4 flex flex-col z-10 shadow-xl">
            <div className="flex items-center justify-between pb-4 border-b" style={{ borderColor: "var(--border)" }}>
              <BrandLogo />
              <button onClick={() => setMobileOpen(false)} aria-label="Close menu" className="p-1.5 rounded-lg hover:bg-slate-100">
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 py-4 space-y-1">
              {navItems.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                      isActive ? "text-white" : "text-[#0f2c33] hover:bg-[#eef7f6]"
                    }`
                  }
                  style={({ isActive }) => (isActive ? { backgroundColor: "var(--primary)" } : undefined)}
                >
                  <Icon className="w-4 h-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
            <button
              onClick={() => {
                logout();
                navigate("/");
              }}
              className="btn-outline w-full py-2.5 flex items-center justify-center gap-2 text-sm text-[#dc2626]"
            >
              <LogOut className="w-4 h-4" /> {t("auth.logout")}
            </button>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header
          className="sticky top-0 z-30 h-16 px-4 lg:px-8 flex items-center justify-between border-b bg-white/95 backdrop-blur"
          style={{ borderColor: "var(--border)" }}
        >
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-[#eef7f6]"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="lg:hidden">
              <BrandLogo compact />
            </div>
            <div className="hidden sm:block">
              <StagePill stage={user?.current_stage || "pregnancy"} />
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleLang}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-semibold hover:bg-[#eef7f6] transition-colors"
              style={{ borderColor: "var(--border)" }}
              aria-label="Toggle language"
            >
              <Globe className="w-3.5 h-3.5 text-[#00a8b5]" />
              {i18n.language === "ta" ? "English" : "தமிழ்"}
            </button>

            <button
              onClick={() => navigate("/app/overview#notifications")}
              className="relative p-2 rounded-xl border hover:bg-[#eef7f6] transition-colors"
              style={{ borderColor: "var(--border)" }}
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unread > 0 && (
                <span
                  className="absolute -top-1 -right-1 w-4.5 h-4.5 min-w-[18px] px-1 rounded-full text-[10px] font-bold text-white flex items-center justify-center"
                  style={{ backgroundColor: "var(--accent)" }}
                >
                  {unread}
                </span>
              )}
            </button>

            <button
              onClick={() => navigate("/app/family")}
              className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
              style={{ backgroundColor: "var(--primary)" }}
              title={user?.full_name || "Account"}
            >
              {(user?.full_name || user?.email || "M")[0].toUpperCase()}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 pb-24 lg:pb-10 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>

        {/* Subtle safety footer */}
        <footer className="hidden lg:block px-8 py-3 border-t text-xs text-center" style={{ borderColor: "var(--border)", color: "var(--muted)" }}>
          {t("common.disclaimer")} {t("common.urgentCall")}
        </footer>
      </div>

      {/* Mobile Bottom Nav */}
      <nav
        className="lg:hidden fixed bottom-0 left-0 right-0 z-30 bg-white border-t grid grid-cols-6 py-1.5"
        style={{ borderColor: "var(--border)" }}
        aria-label="Mobile navigation"
      >
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center py-1 text-[10px] font-medium gap-0.5 ${
                isActive ? "text-[#00a8b5]" : "text-[#6b8185]"
              }`
            }
          >
            <Icon className="w-4 h-4" />
            <span className="truncate max-w-[56px]">{label.split(" ")[0]}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
