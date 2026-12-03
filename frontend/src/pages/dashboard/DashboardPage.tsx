import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { GraduationCap, UsersRound, BookOpen, UserCheck } from "lucide-react";
import { api } from "../../shared/api/axios";
import { ErrorState, LoadingState } from "../../shared/ui/State";

interface DashboardData {
  student_count: number;
  group_count: number;
  course_distribution: Array<{ course: number; count: number }>;
  status_distribution: Array<{ status: string; count: number }>;
  recent_students: Array<{ id: string; full_name: string; enrollment_date: string; status: string; group_id: string | null }>;
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  async function load() {
    setError("");
    try { setData((await api.get<DashboardData>("/api/dashboard")).data); }
    catch (err) { setError(err instanceof Error ? err.message : "Ошибка загрузки"); }
  }

  useEffect(() => { void load(); }, []);
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return <LoadingState />;

  const cards = [
    { title: "Студенты", value: data.student_count, icon: UserCheck },
    { title: "Учебные группы", value: data.group_count, icon: UsersRound },
    { title: "Курсов с студентами", value: data.course_distribution.length, icon: GraduationCap },
    { title: "Статусов", value: data.status_distribution.length, icon: BookOpen },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(({ title, value, icon: Icon }) => (
          <div key={title} className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between"><p className="text-sm text-slate-500">{title}</p><Icon size={18} className="text-slate-400" /></div>
            <p className="mt-3 text-2xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <div className="grid gap-6 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Студенты по курсам</h2>
          <div className="mt-4 space-y-3">{data.course_distribution.length ? data.course_distribution.map((item) => (
            <div key={item.course} className="flex items-center gap-3"><span className="w-16 text-sm text-slate-600">{item.course} курс</span><div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-slate-700" style={{ width: `${data.student_count ? (item.count / data.student_count) * 100 : 0}%` }} /></div><span className="w-8 text-right text-sm font-medium">{item.count}</span></div>
          )) : <p className="text-sm text-slate-500">Нет данных</p>}</div>
        </section>
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Статусы обучения</h2>
          <div className="mt-4 flex flex-wrap gap-2">{data.status_distribution.map((item) => <span key={item.status} className="rounded-lg border border-slate-200 px-3 py-2 text-sm">{item.status}: <b>{item.count}</b></span>)}</div>
        </section>
      </div>
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-4"><h2 className="font-semibold">Последние поступления</h2></div>
        {data.recent_students.length ? <div className="divide-y divide-slate-100">{data.recent_students.map((student) => <Link key={student.id} to={`/students/${student.id}`} className="flex items-center justify-between px-5 py-3.5 hover:bg-slate-50"><div><p className="text-sm font-medium">{student.full_name}</p><p className="mt-0.5 text-xs text-slate-500">{student.status}</p></div><span className="text-sm text-slate-500">{student.enrollment_date}</span></Link>)}</div> : <p className="p-5 text-sm text-slate-500">Студенты ещё не добавлены</p>}
      </section>
    </div>
  );
}
