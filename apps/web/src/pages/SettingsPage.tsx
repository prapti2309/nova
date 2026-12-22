import React, { useEffect, useState } from "react";
import { useAuth, ThemeMode } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export function SettingsPage() {
  const { user, theme, setTheme } = useAuth();
  const [usage, setUsage] = useState<{ requests_count: number; documents_count: number }>({ requests_count: 0, documents_count: 0 });

  useEffect(() => {
    apiFetch<{ requests_count: number; documents_count: number }>("/api/v1/usage").then(setUsage).catch(() => {});
  }, []);

  return (
    <div className="flex-1 p-6 md:p-10 max-w-2xl space-y-6">
      <div>
        <h1 className="text-xl font-medium">Settings</h1>
        <p className="text-xs text-muted">Account, theme preference and usage overview.</p>
      </div>

      <section className="rounded-xl border border-line bg-surface p-5 space-y-3">
        <h2 className="text-xs font-medium uppercase tracking-wider text-muted">Theme</h2>
        <div className="grid grid-cols-3 gap-2 text-xs">
          {(["system", "light", "dark"] as ThemeMode[]).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setTheme(mode)}
              className={`py-2 rounded-lg border capitalize transition ${
                theme === mode ? "border-accent bg-subtle font-medium" : "border-line text-muted hover:text-ink"
              }`}
            >
              {mode}
            </button>
          ))}
        </div>
      </section>

      <section className="rounded-xl border border-line bg-surface p-5 space-y-2 text-xs">
        <h2 className="font-medium uppercase tracking-wider text-muted">Account</h2>
        <div>Name: {user?.full_name}</div>
        <div>Email: {user?.email}</div>
        <div>Email verification: {user?.email_verified ? "Verified" : "Unverified"}</div>
      </section>

      <section className="rounded-xl border border-line bg-surface p-5 space-y-2 text-xs">
        <h2 className="font-medium uppercase tracking-wider text-muted">Usage</h2>
        <div>Total chat requests: {usage.requests_count}</div>
        <div>Total documents uploaded: {usage.documents_count}</div>
      </section>
    </div>
  );
}
