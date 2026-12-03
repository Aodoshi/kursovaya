import { NavLink, Outlet, useLocation } from "react-router-dom";
import { GraduationCap, LayoutDashboard, Settings, UserRound, UsersRound, Menu } from "lucide-react";
import { useState } from "react";

const links = [
  { to: "/dashboard", label: "Обзор", icon: LayoutDashboard },
  { to: "/students", label: "Студенты", icon: UserRound },
  { to: "/groups", label: "Группы", icon: UsersRound },
  { to: "/settings", label: "Настройки", icon: Settings },
];

export function AppLayout() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const title = links.find((link) => location.pathname.startsWith(link.to))?.label ?? "Система";

  return (
    <div className="min-h-screen bg-slate-50">
      <aside className={`fixed inset-y-0 left-0 z-40 w-64 border-r border-slate-200 bg-white transition-transform lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-16 items-center gap-3 border-b border-slate-200 px-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-900 text-white"><GraduationCap size={20} /></div>
          <div><p className="text-sm font-semibold">Учёт студентов</p><p className="text-xs text-slate-500">Колледж</p></div>
        </div>
        <nav className="space-y-1 p-3">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} onClick={() => setOpen(false)} className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium ${isActive ? "bg-slate-100 text-slate-950" : "text-slate-600 hover:bg-slate-50 hover:text-slate-950"}`}>
              <Icon size={18} />{label}
            </NavLink>
          ))}
        </nav>
      </aside>
      {open && <button aria-label="Закрыть меню" className="fixed inset-0 z-30 bg-slate-950/20 lg:hidden" onClick={() => setOpen(false)} />}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center border-b border-slate-200 bg-white px-4 lg:px-7">
          <button type="button" className="mr-3 rounded-md p-2 hover:bg-slate-100 lg:hidden" onClick={() => setOpen(true)} aria-label="Открыть меню"><Menu size={20} /></button>
          <h1 className="text-base font-semibold text-slate-900">{title}</h1>
        </header>
        <main className="p-4 lg:p-7"><Outlet /></main>
      </div>
    </div>
  );
}
