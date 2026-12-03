import { Database, Server } from "lucide-react";

export function SettingsPage() {
  return (
    <div className="max-w-3xl space-y-4">
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-start gap-3"><Database size={20} className="mt-0.5 text-slate-400" /><div><h2 className="font-semibold">Хранилище данных</h2><p className="mt-1 text-sm text-slate-500">Данные студентов и групп сохраняются в JSON-файлах backend-сервиса.</p></div></div>
      </section>
      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-start gap-3"><Server size={20} className="mt-0.5 text-slate-400" /><div><h2 className="font-semibold">API-сервис</h2><p className="mt-1 text-sm text-slate-500">Адрес API: <code className="rounded bg-slate-100 px-1.5 py-0.5">http://localhost:8000</code></p></div></div>
      </section>
    </div>
  );
}
