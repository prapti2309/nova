import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, setCsrfToken } from "../lib/api";

export type ThemeMode = "system" | "light" | "dark";

export interface User {
  id: string;
  full_name: string;
  email: string;
  email_verified: boolean;
  is_admin: boolean;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  theme: ThemeMode;
  setTheme: (mode: ThemeMode) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function applyTheme(mode: ThemeMode) {
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.classList.toggle("dark", mode === "dark" || (mode === "system" && prefersDark));
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setThemeState] = useState<ThemeMode>(() => {
    const saved = localStorage.getItem("nova_theme");
    return saved === "light" || saved === "dark" || saved === "system" ? saved : "system";
  });

  useEffect(() => {
    applyTheme(theme);
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const listener = () => {
      if (theme === "system") applyTheme("system");
    };
    mq.addEventListener("change", listener);
    return () => mq.removeEventListener("change", listener);
  }, [theme]);

  useEffect(() => {
    let active = true;
    fetch("/api/v1/auth/session", { credentials: "include" })
      .then(async (res) => {
        if (!res.ok) return;
        const data = await res.json();
        setCsrfToken(data.csrf_token);
        if (active) {
          setUser(data.user);
          if (data.theme) {
            setThemeState(data.theme);
            localStorage.setItem("nova_theme", data.theme);
          }
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const setTheme = (mode: ThemeMode) => {
    setThemeState(mode);
    localStorage.setItem("nova_theme", mode);
    applyTheme(mode);
    if (user) {
      apiFetch("/api/v1/settings", { method: "PATCH", body: JSON.stringify({ theme: mode }) }).catch(() => {});
    }
  };

  const login = async (email: string, password: string) => {
    const data = await apiFetch<{ user: User; csrf_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setCsrfToken(data.csrf_token);
    setUser(data.user);
  };

  const register = async (fullName: string, email: string, password: string) => {
    const data = await apiFetch<{ user: User; csrf_token: string }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
    setCsrfToken(data.csrf_token);
    setUser(data.user);
  };

  const logout = async () => {
    await apiFetch("/api/v1/auth/logout", { method: "POST" }).catch(() => {});
    setCsrfToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, theme, setTheme, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
