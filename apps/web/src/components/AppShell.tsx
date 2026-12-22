import React, { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  MessageSquare,
  FileText,
  Settings,
  FlaskConical,
  LogOut,
  Menu,
  X,
  ArrowLeft,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition ${
    isActive
      ? "bg-subtle text-ink font-medium"
      : "text-muted hover:bg-subtle/60 hover:text-ink"
  }`;

export function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const inLab = location.pathname.startsWith("/lab");

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full p-3">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2 py-1">
          <div>
            <div className="text-sm font-semibold tracking-tight">N.O.V.A.</div>
            <div className="text-[11px] text-muted">{inLab ? "LAB · Developer" : "CONVERSE"}</div>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="md:hidden p-1 text-muted hover:text-ink"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="space-y-1" aria-label={inLab ? "LAB navigation" : "CONVERSE navigation"}>
          {!inLab ? (
            <>
              <NavLink to="/converse" onClick={() => setMobileOpen(false)} className={linkCls}>
                <MessageSquare className="h-4 w-4" /> Conversations
              </NavLink>
              <NavLink to="/documents" onClick={() => setMobileOpen(false)} className={linkCls}>
                <FileText className="h-4 w-4" /> Documents
              </NavLink>
              <NavLink to="/settings" onClick={() => setMobileOpen(false)} className={linkCls}>
                <Settings className="h-4 w-4" /> Settings
              </NavLink>
            </>
          ) : (
            <>
              <NavLink to="/converse" onClick={() => setMobileOpen(false)} className={linkCls}>
                <ArrowLeft className="h-4 w-4" /> Back to CONVERSE
              </NavLink>
              <div className="pt-3 px-3 text-[11px] font-medium uppercase tracking-wider text-muted">LAB</div>
              <NavLink to="/lab/models" onClick={() => setMobileOpen(false)} className={linkCls}>Models</NavLink>
              <NavLink to="/lab/datasets" onClick={() => setMobileOpen(false)} className={linkCls}>Datasets</NavLink>
              <NavLink to="/lab/training" onClick={() => setMobileOpen(false)} className={linkCls}>Training</NavLink>
              <NavLink to="/lab/experiments" onClick={() => setMobileOpen(false)} className={linkCls}>Experiments</NavLink>
              <NavLink to="/lab/checkpoints" onClick={() => setMobileOpen(false)} className={linkCls}>Checkpoints</NavLink>
            </>
          )}
        </nav>
      </div>

      <div className="space-y-2 pt-3 border-t border-line">
        {!inLab && user?.is_admin && (
          <NavLink to="/lab/models" onClick={() => setMobileOpen(false)} className={linkCls}>
            <FlaskConical className="h-4 w-4" /> Developer LAB
          </NavLink>
        )}
        <div className="flex items-center justify-between px-2 py-1.5">
          <div className="min-w-0">
            <div className="text-xs font-medium truncate">{user?.full_name}</div>
            <div className="text-[11px] text-muted truncate">{user?.email}</div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            aria-label="Sign out"
            className="p-1.5 rounded-lg text-muted hover:text-red-500 hover:bg-red-500/10"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-canvas text-ink">
      <aside className="hidden md:block w-60 shrink-0 border-r border-line bg-surface">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden flex">
          <div className="w-64 bg-surface border-r border-line h-full">{sidebarContent}</div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="md:hidden h-12 border-b border-line bg-surface px-4 flex items-center gap-3">
          <button type="button" onClick={() => setMobileOpen(true)} aria-label="Open navigation">
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-semibold">N.O.V.A.</span>
        </header>
        <main className="flex-1 min-w-0 flex flex-col">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
