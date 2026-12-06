import { useEffect, useState, type FormEvent } from "react";
import type { GroupPayload, StudentGroup } from "../../../entities/group/model/types";

interface Props {
  group?: StudentGroup;
  busy?: boolean;
  error?: string;
  onSubmit: (payload: GroupPayload) => void;
  onCancel: () => void;
}

export function GroupForm({ group, busy, error, onSubmit, onCancel }: Props) {
  const [form, setForm] = useState<GroupPayload>({
    name: "", specialty: "", course: 1, enrollment_year: new Date().getFullYear(), max_students: 25, department_id: null,
  });

  useEffect(() => {
    if (group) setForm({
      name: group.name,
      specialty: group.specialty,
      course: group.course,
      enrollment_year: group.enrollment_year,
      max_students: group.max_students,
      department_id: group.department_id,
    });
  }, [group]);

  return (
    <form onSubmit={(event) => { event.preventDefault(); onSubmit(form); }}>
      <div className="grid gap-4 p-5 sm:grid-cols-2">
        <label>Название<input className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
        <label>Специальность<input className="input" required value={form.specialty} onChange={(e) => setForm({ ...form, specialty: e.target.value })} /></label>
        <label>Курс<input className="input" type="number" min={1} max={6} required value={form.course} onChange={(e) => setForm({ ...form, course: Number(e.target.value) })} /></label>
        <label>Год поступления<input className="input" type="number" min={2000} max={2100} required value={form.enrollment_year} onChange={(e) => setForm({ ...form, enrollment_year: Number(e.target.value) })} /></label>
        <label>Максимум студентов<input className="input" type="number" min={1} max={500} required value={form.max_students} onChange={(e) => setForm({ ...form, max_students: Number(e.target.value) })} /></label>
        <label className="sm:col-span-2">Отделение (ID)<input className="input" value={form.department_id ?? ""} onChange={(e) => setForm({ ...form, department_id: e.target.value || null })} /></label>
      </div>
      {error && <p className="px-5 text-sm text-red-600">{error}</p>}
      <div className="flex justify-end gap-3 border-t border-slate-200 px-5 py-4">
        <button type="button" onClick={onCancel} className="btn-secondary">Отмена</button>
        <button type="submit" disabled={busy} className="btn-primary">{busy ? "Сохранение..." : "Сохранить"}</button>
      </div>
    </form>
  );
}
