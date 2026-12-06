import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layout/AppLayout";
import { DashboardPage } from "../pages/dashboard/DashboardPage";
import { StudentsPage } from "../pages/students/StudentsPage";
import { StudentDetailsPage } from "../pages/students/StudentDetailsPage";
import { GroupsPage } from "../pages/groups/GroupsPage";
import { GroupDetailsPage } from "../pages/groups/GroupDetailsPage";
import { SettingsPage } from "../pages/settings/SettingsPage";
import { AuthProvider, useAuth } from "./auth";
import { LoginPage } from "../pages/auth/LoginPage";

function ProtectedLayout() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-sm text-slate-500">Загрузка...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <AppLayout />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/students" element={<StudentsPage />} />
        <Route path="/students/:id" element={<StudentDetailsPage />} />
        <Route path="/groups" element={<GroupsPage />} />
        <Route path="/groups/:id" element={<GroupDetailsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<div className="p-8 text-center">404 — Страница не найдена</div>} />
    </Routes>
  );
}

export function App() {
  return <AuthProvider><AppRoutes /></AuthProvider>;
}
