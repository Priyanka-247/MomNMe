import React, { createContext, useContext, useEffect, useState } from "react";
import i18n from "../i18n";
import { apiFetch, getToken, setToken } from "../lib/api";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: "mother" | "partner" | "admin" | "clinician";
  preferred_language: "en" | "ta";
  city?: string;
  state?: string;
  onboarding_completed: boolean;
  current_stage: "pre_pregnancy" | "pregnancy" | "postpartum";
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthUser>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "mother" | "partner";
    preferred_language: "en" | "ta";
  }) => Promise<AuthUser>;
  logout: () => void;
  refreshUser: () => Promise<AuthUser | null>;
  setLanguage: (lang: "en" | "ta") => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async (): Promise<AuthUser | null> => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const me = await apiFetch<AuthUser>("/auth/me");
      setUser(me);
      if (me.preferred_language) {
        i18n.changeLanguage(me.preferred_language);
        localStorage.setItem("momnme_lang", me.preferred_language);
      }
      return me;
    } catch {
      setToken(null);
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: AuthUser }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "mother" | "partner";
    preferred_language: "en" | "ta";
  }) => {
    const res = await apiFetch<{ access_token: string; user: AuthUser }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    apiFetch("/auth/logout", { method: "POST" }).catch(() => {});
    setToken(null);
    setUser(null);
  };

  const setLanguage = (lang: "en" | "ta") => {
    i18n.changeLanguage(lang);
    localStorage.setItem("momnme_lang", lang);
    if (getToken()) {
      apiFetch("/profile", {
        method: "PUT",
        body: JSON.stringify({ preferred_language: lang }),
      }).catch(() => {});
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, setLanguage }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
