import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, FileUp, Pencil, Plus, RotateCcw, Trash2 } from "lucide-react";
import { studentApi, type StudentFilters } from "../../entities/student/api/studentApi";
import { groupApi } from "../../entities/group/api/groupApi";
import type { Student, StudentPayload, StudentPage } from "../../entities/student/model/types";
import type { StudentGroup } from "../../entities/group/model/types";
import { StudentForm } from "../../features/students/ui/StudentForm";
import { Modal } from "../../shared/ui/Modal";
import { ConfirmDialog } from "../../shared/ui/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../../shared/ui/State";
import { useAuth } from "../../app/auth";

export function StudentsPage() {
  const { user } = useAuth();
  const canCreate = user?.role === "администратор" || user?.role === "заведующий";
  const canArchive = canCreate;
  const canEdit = canCreate || user?.role === "куратор";
  const canExport = user?.role !== "куратор";
  const [params, setParams] = useSearchParams();
  const [pageData, setPageData] = useState<StudentPage | null>(null);
  const [groups, setGroups] = useState<StudentGroup[]>([]);
  const [error, setError] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Student | undefined>();
  const [deleting, setDeleting] = useState<Student | undefined>();
  const [busy, setBusy] = useState(false);
  const [importReport, setImportReport] = useState("");

  const search = params.get("search") ?? "";
  const groupId = params.get("group_id") ?? "";
  const status = params.get("status") ?? "";
  const sort = params.get("sort") ?? "name";
  const course = params.get("course") ?? "";
  const archivedOnly = params.get("archived") === "1";
  const page = Number(params.get("page") ?? "1");

  async function load() {
    setError("");
    try {
      const filters: StudentFilters = { search: search || undefined, group_id: groupId || undefined, course: course ? Number(course) : undefined, status: status || undefined, sort, page, size: 20, archived_only: archivedOnly };
      const [students, groupList] = await Promise.all([studentApi.list(filters), groupApi.list()]);
      setPageData(students);
      setGroups(groupList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка загрузки");
    }
  }

  useEffect(() => { void load();     }, [search, groupId, course, status, sort, page, archivedOnly]);

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    if (key !== "page") next.set("page", "1");
    setParams(next);
  }

  function openCreate() { setEditing(undefined); setFormOpen(true); }
  function openEdit(student: Student) { setEditing(student); setFormOpen(true); }

  async function submit(payload: StudentPayload) {
    setBusy(true);
    setError("");
    try {
      if (editing) await studentApi.update(editing.id, payload);
      else await studentApi.create(payload);
      setFormOpen(false);
      await load();
    } catch (err) { setError(err instanceof Error ? err.message : "Ошибка сохранения"); }
    finally { setBusy(false); }
  }

  async function remove() {
    if (!deleting) return;
    setBusy(true);
    try { await studentApi.remove(deleting.id); setDeleting(undefined); await load(); }
    catch (err) { setError(err instanceof Error ? err.message : "Ошибка удаления"); }
    finally { setBusy(false); }
  }

  async function exportCsv() {
    try {
      const blob = await studentApi.exportCsv({
        search: search || undefined,
        group_id: groupId || undefined,
        course: course ? Number(course) : undefined,
        status: status || undefined,
        sort,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "students.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка экспорта");
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div />
        <div className="flex gap-2">
          {canCreate && <label className="btn-secondary cursor-pointer"><FileUp size={16} className="mr-2" />Импорт Excel
            <input type="file" accept=".xlsx" className="hidden" onChange={async (event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              setBusy(true);
              setImportReport("");
              try {
                const report = await studentApi.importExcel(file);
                setImportReport(`Всего: ${report.total}; импортировано: ${report.created}; пропущено: ${report.skipped}${report.errors.length ? `; ошибок: ${report.errors.map((item) => `строка ${item.row}: ${item.error}`).join("; ")}` : ""}`);
                await load();
              } catch (err) {
                setError(err instanceof Error ? err.message : "Ошибка импорта");
              } finally {
                setBusy(false);
                event.target.value = "";
              }
            }} />
          </label>}
          {canExport && <button type="button" onClick={exportCsv} className="btn-secondary"><Download size={16} className="mr-2" />CSV</button>}
          {canCreate && <button type="button" onClick={openCreate} className="btn-primary"><Plus size={16} className="mr-2" />Добавить студента</button>}
        </div>
      </div>
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 md:grid-cols-5">
        <input className="input mt-0" placeholder="Поиск по ФИО" value={search} onChange={(e) => setFilter("search", e.target.value)} />
        <select className="input mt-0" value={groupId} onChange={(e) => setFilter("group_id", e.target.value)}><option value="">Все группы</option>{groups.map((group) => <option key={group.id} value={group.id}>{group.name}</option>)}</select>
        <select className="input mt-0" value={status} onChange={(e) => setFilter("status", e.target.value)}><option value="">Все статусы</option><option>обучается</option><option>отчислен</option><option>академический отпуск</option><option>выпускник</option></select>
        <select className="input mt-0" value={sort} onChange={(e) => setFilter("sort", e.target.value)}><option value="name">По имени А–Я</option><option value="name_desc">По имени Я–А</option><option value="enrollment_date">По поступлению</option><option value="enrollment_date_desc">По поступлению ↓</option></select>
        <select className="input mt-0" value={course} onChange={(e) => setFilter("course", e.target.value)}><option value="">Все курсы</option>{[1,2,3,4,5,6].map((item) => <option key={item} value={item}>{item} курс</option>)}</select>
        <select className="input mt-0" value={archivedOnly ? "archive" : "active"} onChange={(e) => setFilter("archived", e.target.value === "archive" ? "1" : "")}><option value="active">Активные студенты</option><option value="archive">Архив</option></select>
      </div>
      {importReport && <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">{importReport}</div>}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {!pageData ? <LoadingState /> : pageData.items.length === 0 ? <EmptyState title="Студенты не найдены" description="Измените параметры поиска или добавьте первого студента." /> : (
        <>
          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">ФИО</th><th className="px-5 py-3">Группа</th><th className="px-5 py-3">Статус</th><th className="px-5 py-3">Поступление</th><th className="px-5 py-3 text-right">Действия</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {pageData.items.map((student) => (
                  <tr key={student.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3"><Link to={`/students/${student.id}`} className="font-medium text-slate-900 hover:text-brand-600">{[student.last_name, student.first_name, student.middle_name].filter(Boolean).join(" ")}</Link><p className="mt-0.5 text-xs text-slate-500">{student.email}</p></td>
                    <td className="px-5 py-3">{groups.find((group) => group.id === student.group_id)?.name ?? "—"}</td>
                    <td className="px-5 py-3"><span className="rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-700">{student.status}</span></td>
                    <td className="px-5 py-3 text-slate-600">{student.enrollment_date}</td>
                    <td className="px-5 py-3"><div className="flex justify-end gap-1">
                      {archivedOnly ? (
                        canCreate &&
                        <button type="button" onClick={async () => { try { await studentApi.restore(student.id); await load(); } catch (err) { setError(err instanceof Error ? err.message : "Ошибка восстановления"); } }} className="rounded-md p-2 text-slate-500 hover:bg-green-50 hover:text-green-700" aria-label="Восстановить"><RotateCcw size={16} /></button>
                      ) : (
                        <>
                          {canEdit && <button type="button" onClick={() => openEdit(student)} className="rounded-md p-2 text-slate-500 hover:bg-slate-100" aria-label="Редактировать"><Pencil size={16} /></button>}
                          {canArchive && <button type="button" onClick={() => setDeleting(student)} className="rounded-md p-2 text-slate-500 hover:bg-red-50 hover:text-red-600" aria-label="Архивировать"><Trash2 size={16} /></button>}
                        </>
                      )}
                    </div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between text-sm text-slate-500"><span>{pageData.total} записей</span><div className="flex gap-2"><button type="button" disabled={page <= 1} onClick={() => setFilter("page", String(page - 1))} className="btn-secondary">Назад</button><button type="button" disabled={page >= pageData.pages} onClick={() => setFilter("page", String(page + 1))} className="btn-secondary">Вперёд</button></div></div>
        </>
      )}
      <Modal title={editing ? "Редактирование студента" : "Новый студент"} open={formOpen} onClose={() => setFormOpen(false)}>
        <StudentForm student={editing} groups={groups} busy={busy} error={error} onSubmit={(payload) => void submit(payload)} onCancel={() => setFormOpen(false)} />
      </Modal>
      <ConfirmDialog open={Boolean(deleting)} title="Удалить студента?" description={deleting ? `Будет удалён студент ${deleting.last_name} ${deleting.first_name}.` : ""} onClose={() => setDeleting(undefined)} onConfirm={() => void remove()} busy={busy} />
    </div>
  );
}
