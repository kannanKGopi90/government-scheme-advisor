import { Navigate, Route, Routes } from "react-router-dom";
import { AdminLayout } from "@/layouts/AdminLayout";
import { CitizenLayout } from "@/layouts/CitizenLayout";
import { AnalyticsPage } from "@/pages/admin/AnalyticsPage";
import { DocumentsPage } from "@/pages/admin/DocumentsPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { ChatPage } from "@/pages/citizen/ChatPage";
import { DashboardPage } from "@/pages/citizen/DashboardPage";
import { EligibilityPage } from "@/pages/citizen/EligibilityPage";
import { ProfilePage } from "@/pages/citizen/ProfilePage";
import { ProtectedRoute } from "@/routes/ProtectedRoute";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<CitizenLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/eligibility" element={<EligibilityPage />} />
          <Route path="/profile" element={<ProfilePage />} />
        </Route>
      </Route>

      <Route element={<ProtectedRoute requiredRole="admin" />}>
        <Route element={<AdminLayout />}>
          <Route path="/admin/documents" element={<DocumentsPage />} />
          <Route path="/admin/analytics" element={<AnalyticsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
