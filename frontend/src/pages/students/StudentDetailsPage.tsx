import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { studentApi } from "../../entities/student/api/studentApi";
import { groupApi } from "../../entities/group/api/groupApi";
import type { Student } from "../../entities/student/model/types";
import type { StudentGroup } from "../../entities/group/model/types";
import { ErrorState, LoadingState } from "../../shared/ui/State";
import { useAuth } from "../../app/auth";

export function StudentDetailsPage() {
  const { user } = useAuth();
  const canTransfer = user?.role === "администратор" || user?.role === "заведующий";
  const { id } = useParams();
  const [student, setStudent] = useState<Student | null>(null);
  const [groups, setGroups] = useState<StudentGroup[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    if (!id) return;
    setError("");
    try {
      const [studentData, groupData] = await Promise.all([studentApi.get(id), groupApi.list()]);
      setStudent(studentData);
      setGroups(groupData);
    } catch (err) { setError(err instanceof Error ? err.message : "Ошибка загрузки"); }
  }

  useEffect(() => { void load(); }, [id]);

  async function move(groupId: string) {
    if (!id) return;
    setBusy(true);
    setError("");
    try { setStudent(await studentApi.move(id, groupId || null)); await load(); }
    catch (err) { setError(err instanceof Error ? err.message : "Не удалось перевести студента"); }
    finally { setBusy(false); }
  }

  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!student) return <LoadingState />;
  const group = groups.find((item) => item.id === student.group_id);
  const fields = [
    ["Дата рождения", student.birth_date],
    ["Пол", student.gender],
    ["Телефон", student.phone],
    ["Email", student.email],
    ["Адрес", student.address],
    ["Дата поступления", student.enrollment_date],
    ["Специальность", student.specialty],
  ];

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <Link to="/students" className="inline-flex items-center text-sm text-slate-600 hover:text-slate-900"><ArrowLeft size={16} className="mr-2" />К списку студентов</Link>
      <div className="rounded-xl border border-slate-200 bg-white">
        <div className="flex flex-col gap-4 border-b border-slate-200 px-6 py-5 sm:flex-row sm:items-center sm:justify-between">
          <div><p className="text-xs uppercase text-slate-500">Карточка студента</p><h2 className="mt-1 text-xl font-semibold">{student.last_name} {student.first_name} {student.middle_name ?? ""}</h2></div>
          <span className="w-fit rounded-md bg-slate-100 px-3 py-1.5 text-sm">{student.status}</span>
        </div>
        <dl className="grid gap-px bg-slate-200 sm:grid-cols-2">{fields.map(([label, value]) => <div key={label} className="bg-white px-6 py-4"><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-1 text-sm font-medium">{value}</dd></div>)}</dl>
        <div className="border-t border-slate-200 px-6 py-5">
          <label>Учебная группа
            <select className="input max-w-sm" disabled={busy || !canTransfer} value={student.group_id ?? ""} onChange={(e) => move(e.target.value)}><option value="">Без группы</option>{groups.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
          </label>
          {group && <Link to={`/groups/${group.id}`} className="mt-3 inline-block text-sm text-brand-600 hover:underline">Открыть группу {group.name}</Link>}
        </div>
      </div>
    </div>
  );
}
