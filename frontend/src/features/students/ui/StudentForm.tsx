import { useEffect, useState, type FormEvent } from "react";
import type { Student, StudentPayload } from "../../../entities/student/model/types";
import type { StudentGroup } from "../../../entities/group/model/types";

interface Props {
  student?: Student;
  groups: StudentGroup[];
  busy?: boolean;
  error?: string;
  onSubmit: (payload: StudentPayload) => void;
  onCancel: () => void;
}

const emptyPayload: StudentPayload = {
  last_name: "", first_name: "", middle_name: null, birth_date: "", gender: "мужской",
  phone: "", email: "", address: "", enrollment_date: "", specialty: "",
  group_id: null, status: "обучается",
};

export function StudentForm({ student, groups, busy, error, onSubmit, onCancel }: Props) {
  const [form, setForm] = useState<StudentPayload>(emptyPayload);

  useEffect(() => {
    if (student) setForm({ ...student });
  }, [student]);

  function update<K extends keyof StudentPayload>(key: K, value: StudentPayload[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!form.last_name.trim() || !form.first_name.trim() || !form.birth_date || !form.enrollment_date || !form.address.trim()) return;
    onSubmit({ ...form, middle_name: form.middle_name?.trim() || null });
  }

  const input = "input";
  return (
    <form onSubmit={submit}>
      <div className="grid gap-4 p-5 sm:grid-cols-2">
        <label>Фамилия<input className={input} required value={form.last_name} onChange={(e) => update("last_name", e.target.value)} /></label>
        <label>Имя<input className={input} required value={form.first_name} onChange={(e) => update("first_name", e.target.value)} /></label>
        <label>Отчество<input className={input} value={form.middle_name ?? ""} onChange={(e) => update("middle_name", e.target.value)} /></label>
        <label>Дата рождения<input className={input} type="date" required value={form.birth_date} onChange={(e) => update("birth_date", e.target.value)} /></label>
        <label>Пол<select className={input} value={form.gender} onChange={(e) => update("gender", e.target.value as StudentPayload["gender"])}><option>мужской</option><option>женский</option></select></label>
        <label>Телефон<input className={input} required value={form.phone} onChange={(e) => update("phone", e.target.value)} /></label>
        <label>Email<input className={input} type="email" required value={form.email} onChange={(e) => update("email", e.target.value)} /></label>
        <label>Дата поступления<input className={input} type="date" required value={form.enrollment_date} onChange={(e) => update("enrollment_date", e.target.value)} /></label>
        <label className="sm:col-span-2">Адрес<input className={input} required value={form.address} onChange={(e) => update("address", e.target.value)} /></label>
        <label>Специальность<input className={input} required value={form.specialty} onChange={(e) => update("specialty", e.target.value)} /></label>
        <label>Группа<select className={input} value={form.group_id ?? ""} onChange={(e) => update("group_id", e.target.value || null)}><option value="">Без группы</option>{groups.map((group) => <option key={group.id} value={group.id}>{group.name}</option>)}</select></label>
        <label>Статус<select className={input} value={form.status} onChange={(e) => update("status", e.target.value as StudentPayload["status"])}><option>обучается</option><option>отчислен</option><option>академический отпуск</option><option>выпускник</option></select></label>
      </div>
      {error && <p className="px-5 text-sm text-red-600">{error}</p>}
      <div className="flex justify-end gap-3 border-t border-slate-200 px-5 py-4">
        <button type="button" onClick={onCancel} className="btn-secondary">Отмена</button>
        <button type="submit" disabled={busy} className="btn-primary">{busy ? "Сохранение..." : "Сохранить"}</button>
      </div>
    </form>
  );
}
