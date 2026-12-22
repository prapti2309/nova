import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AppShell } from "./components/AppShell";
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage, VerifyEmailPage } from "./pages/AuthPages";
import { ConversePage } from "./pages/ConversePage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { LabPage } from "./pages/LabPage";

function Protected({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center bg-canvas text-muted text-sm">Loading N.O.V.A....</div>;
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center bg-canvas text-muted text-sm">Loading N.O.V.A....</div>;
  }
  if (!user) return <Navigate to="/login" replace />;
  if (!user.is_admin) return <Navigate to="/converse" replace />;
  return <>{children}</>;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />

          <Route element={<Protected><AppShell /></Protected>}>
            <Route path="/converse" element={<ConversePage />} />
            <Route path="/converse/:id" element={<ConversePage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/lab/models" element={<AdminRoute><LabPage section="models" /></AdminRoute>} />
            <Route path="/lab/datasets" element={<AdminRoute><LabPage section="datasets" /></AdminRoute>} />
            <Route path="/lab/training" element={<AdminRoute><LabPage section="training" /></AdminRoute>} />
            <Route path="/lab/experiments" element={<AdminRoute><LabPage section="experiments" /></AdminRoute>} />
            <Route path="/lab/checkpoints" element={<AdminRoute><LabPage section="checkpoints" /></AdminRoute>} />
          </Route>

          <Route path="*" element={<Navigate to="/converse" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
