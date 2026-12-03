import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layout/AppLayout";
import { DashboardPage } from "../pages/dashboard/DashboardPage";
import { StudentsPage } from "../pages/students/StudentsPage";
import { StudentDetailsPage } from "../pages/students/StudentDetailsPage";
import { GroupsPage } from "../pages/groups/GroupsPage";
import { GroupDetailsPage } from "../pages/groups/GroupDetailsPage";
import { SettingsPage } from "../pages/settings/SettingsPage";

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/students" element={<StudentsPage />} />
        <Route path="/students/:id" element={<StudentDetailsPage />} />
        <Route path="/groups" element={<GroupsPage />} />
        <Route path="/groups/:id" element={<GroupDetailsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
