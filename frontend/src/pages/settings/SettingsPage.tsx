import { useEffect, useState, type FormEvent } from "react";
import { Database, Server, Users } from "lucide-react";
import { api } from "../../shared/api/axios";
import { useAuth } from "../../app/auth";

interface Backup { name: string; files: string[] }
interface ManagedUser { id: string; login: string; full_name: string; role: string; department_id: string | null; group_id: string | null }

export function SettingsPage() {
  const { user } = useAuth();
  const [backups, setBackups] = useState<Backup[]>([]);
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [message, setMessage] = useState("");
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("куратор");
  const [departmentId, setDepartmentId] = useState("");
  const [groupId, setGroupId] = useState("");

  async function load() {
    if (user?.role !== "администратор") return;
    try {
      const [backupResponse, userResponse] = await Promise.all([
        api.get<Backup[]>("/api/backups"),
        api.get<ManagedUser[]>("/api/auth/users"),
      ]);
      setBackups(backupResponse.data);
      setUsers(userResponse.data);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Ошибка загрузки настроек");
    }
  }

  useEffect(() => { void load(); }, [user]);
  if (user?.role !== "администратор") return <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600">Настройки доступны только администратора.</div>;

  async function createBackup() {
    try {
      await api.post("/api/backups");
      setMessage("Резервная копия создана.");
      await load();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Ошибка резервного копирования"); }
  }

  async function restoreBackup(name: string) {
    if (!window.confirm(`Восстановить резервную копию ${name}?`)) return;
    try {
      await api.post("/api/backups/restore", { name });
      setMessage(`Резервная копия ${name} восстановлена.`);
      await load();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Ошибка восстановления"); }
  }

  async function createUser(event: FormEvent) {
    event.preventDefault();
    try {
      await api.post("/api/auth/users", {
        login,
        password,
        full_name: fullName,
        role,
        department_id: departmentId || null,
        group_id: groupId || null,
      });
      setLogin(""); setPassword(""); setFullName(""); setDepartmentId(""); setGroupId("");
      setMessage("Пользователь создан.");
      await load();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Ошибка создания пользователя"); }
  }

  return (
    <div className="max-w-3xl space-y-4">
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-start gap-3"><Database size={20} className="mt-0.5 text-slate-400" /><div><h2 className="font-semibold">Хранилище данных</h2><p className="mt-1 text-sm text-slate-500">Данные студентов и групп сохраняются в JSON-файлах backend-сервиса.</p></div></div>
      </section>
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-start gap-3"><Server size={20} className="mt-0.5 text-slate-400" /><div><h2 className="font-semibold">API-сервис</h2><p className="mt-1 text-sm text-slate-500">Адрес API: <code className="rounded bg-slate-100 px-1.5 py-0.5">http://localhost:8000</code></p></div></div>
      </section>
      {message && <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm">{message}</div>}
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="font-semibold">Резервное копирование</h2>
        <button type="button" className="btn-primary mt-4" onClick={() => void createBackup()}>Создать копию</button>
        <div className="mt-4 space-y-2">{backups.map((backup) => <div key={backup.name} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-sm"><span>{backup.name}</span><button type="button" className="btn-secondary" onClick={() => void restoreBackup(backup.name)}>Восстановить</button></div>)}</div>
      </section>
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-center gap-2"><Users size={18} /><h2 className="font-semibold">Пользователи</h2></div>
        <form className="mt-4 grid gap-3 sm:grid-cols-2" onSubmit={createUser}>
          <input className="input mt-0" placeholder="Логин" value={login} onChange={(e) => setLogin(e.target.value)} required />
          <input className="input mt-0" type="password" placeholder="Пароль" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <input className="input mt-0" placeholder="ФИО" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
          <select className="input mt-0" value={role} onChange={(e) => setRole(e.target.value)}><option>администратор</option><option>заведующий</option><option>куратор</option></select>
          <input className="input mt-0" placeholder="ID отделения" value={departmentId} onChange={(e) => setDepartmentId(e.target.value)} />
          <input className="input mt-0" placeholder="ID группы для куратора" value={groupId} onChange={(e) => setGroupId(e.target.value)} />
          <button type="submit" className="btn-primary sm:col-span-2">Создать пользователя</button>
        </form>
        <div className="mt-4 space-y-2">{users.map((item) => <div key={item.id} className="rounded-lg border border-slate-200 p-3 text-sm"><b>{item.full_name}</b> · {item.login} · {item.role}</div>)}</div>
      </section>
    </div>
  );
}
