import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email, password);
      navigate("/converse", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas px-4">
      <div className="w-full max-w-sm rounded-xl border border-line bg-surface p-7 space-y-5">
        <div>
          <h1 className="text-lg font-semibold">N.O.V.A.</h1>
          <p className="text-xs text-muted">Build. Train. Think. Evolve.</p>
        </div>
        {error && <div role="alert" className="text-xs text-red-500 border border-red-500/30 bg-red-500/10 rounded-lg p-2.5">{error}</div>}
        <form onSubmit={onSubmit} className="space-y-3.5 text-sm">
          <div>
            <label htmlFor="email" className="block text-xs text-muted mb-1">Email</label>
            <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          </div>
          <div>
            <label htmlFor="password" className="block text-xs text-muted mb-1">Password</label>
            <input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          </div>
          <button type="submit" disabled={busy} className="w-full rounded-lg bg-accent text-white py-2 text-sm font-medium disabled:opacity-50">
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
        <p className="text-xs text-muted text-center space-x-3">
          <Link to="/forgot-password" className="text-accent hover:underline">Forgot password?</Link>
          <span>·</span>
          <Link to="/verify-email" className="text-accent hover:underline">Verify email</Link>
        </p>
        <p className="text-xs text-muted text-center">
          No account? <Link to="/register" className="text-accent hover:underline">Register</Link>
        </p>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await register(fullName, email, password);
      navigate("/converse", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas px-4">
      <div className="w-full max-w-sm rounded-xl border border-line bg-surface p-7 space-y-5">
        <div>
          <h1 className="text-lg font-semibold">Create N.O.V.A. account</h1>
          <p className="text-xs text-muted">Neural Operations &amp; Virtual Architecture</p>
        </div>
        {error && <div role="alert" className="text-xs text-red-500 border border-red-500/30 bg-red-500/10 rounded-lg p-2.5">{error}</div>}
        <form onSubmit={onSubmit} className="space-y-3.5 text-sm">
          <div>
            <label htmlFor="name" className="block text-xs text-muted mb-1">Full name</label>
            <input id="name" type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          </div>
          <div>
            <label htmlFor="remail" className="block text-xs text-muted mb-1">Email</label>
            <input id="remail" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          </div>
          <div>
            <label htmlFor="rpw" className="block text-xs text-muted mb-1">Password (min 8 characters)</label>
            <input id="rpw" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          </div>
          <button type="submit" disabled={busy} className="w-full rounded-lg bg-accent text-white py-2 text-sm font-medium disabled:opacity-50">
            {busy ? "Creating..." : "Create account"}
          </button>
        </form>
        <p className="text-xs text-muted text-center">
          Have an account? <Link to="/login" className="text-accent hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await fetch("/api/v1/auth/password-reset/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const data = await res.json();
      setMsg(data.message || "If an account exists for that email, a reset instruction has been sent.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas px-4">
      <div className="w-full max-w-sm rounded-xl border border-line bg-surface p-7 space-y-5">
        <h1 className="text-lg font-semibold">Reset password</h1>
        {msg && <div className="text-xs border border-accent/40 bg-subtle rounded-lg p-2.5">{msg}</div>}
        <form onSubmit={onSubmit} className="space-y-3.5 text-sm">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Your email address" className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          <button type="submit" disabled={busy} className="w-full rounded-lg bg-accent text-white py-2 text-sm font-medium disabled:opacity-50">
            {busy ? "Sending..." : "Request reset link"}
          </button>
        </form>
        <p className="text-xs text-muted text-center space-x-3">
          <Link to="/reset-password" className="text-accent hover:underline">Have a token?</Link>
          <span>·</span>
          <Link to="/login" className="text-accent hover:underline">Back to sign in</Link>
        </p>
      </div>
    </div>
  );
}

export function ResetPasswordPage() {
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    if (password.length < 8) { setError("Password must be at least 8 characters."); return; }
    if (password !== confirm) { setError("Passwords do not match."); return; }
    setBusy(true);
    try {
      const res = await fetch("/api/v1/auth/password-reset/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        setError(d.detail || "Invalid or expired reset token.");
        return;
      }
      setMsg("Password updated. Existing sessions have been revoked. You can now sign in.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas px-4">
      <div className="w-full max-w-sm rounded-xl border border-line bg-surface p-7 space-y-5">
        <h1 className="text-lg font-semibold">Set new password</h1>
        {error && <div role="alert" className="text-xs text-red-500 border border-red-500/30 bg-red-500/10 rounded-lg p-2.5">{error}</div>}
        {msg && <div className="text-xs border border-accent/40 bg-subtle rounded-lg p-2.5">{msg}</div>}
        <form onSubmit={onSubmit} className="space-y-3.5 text-sm">
          <input type="text" required value={token} onChange={(e) => setToken(e.target.value)} placeholder="Reset token" className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="New password" className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          <input type="password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="Confirm password" className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          <button type="submit" disabled={busy} className="w-full rounded-lg bg-accent text-white py-2 text-sm font-medium disabled:opacity-50">
            {busy ? "Updating..." : "Reset password"}
          </button>
        </form>
        <p className="text-xs text-muted text-center"><Link to="/login" className="text-accent hover:underline">Back to sign in</Link></p>
      </div>
    </div>
  );
}

export function VerifyEmailPage() {
  const [token, setToken] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    setBusy(true);
    try {
      const res = await fetch("/api/v1/auth/verify-email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        setError(d.detail || "Invalid or expired verification token.");
        return;
      }
      setMsg("Email verified successfully.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas px-4">
      <div className="w-full max-w-sm rounded-xl border border-line bg-surface p-7 space-y-5">
        <h1 className="text-lg font-semibold">Verify email</h1>
        {error && <div role="alert" className="text-xs text-red-500 border border-red-500/30 bg-red-500/10 rounded-lg p-2.5">{error}</div>}
        {msg && <div className="text-xs border border-accent/40 bg-subtle rounded-lg p-2.5">{msg}</div>}
        <form onSubmit={onSubmit} className="space-y-3.5 text-sm">
          <input type="text" required value={token} onChange={(e) => setToken(e.target.value)} placeholder="Verification token" className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm" />
          <button type="submit" disabled={busy} className="w-full rounded-lg bg-accent text-white py-2 text-sm font-medium disabled:opacity-50">
            {busy ? "Verifying..." : "Verify email"}
          </button>
        </form>
        <p className="text-xs text-muted text-center"><Link to="/login" className="text-accent hover:underline">Back to sign in</Link></p>
      </div>
    </div>
  );
}
