import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Pencil, Plus, Trash2, UsersRound } from "lucide-react";
import { groupApi } from "../../entities/group/api/groupApi";
import type { GroupPayload, StudentGroup } from "../../entities/group/model/types";
import { GroupForm } from "../../features/groups/ui/GroupForm";
import { Modal } from "../../shared/ui/Modal";
import { ConfirmDialog } from "../../shared/ui/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../../shared/ui/State";
import { useAuth } from "../../app/auth";

export function GroupsPage() {
  const { user } = useAuth();
  const canCreateOrEdit = user?.role === "администратор" || user?.role === "заведующий";
  const canDelete = user?.role === "администратор";
  const [groups, setGroups] = useState<StudentGroup[]>([]);
  const [error, setError] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<StudentGroup | undefined>();
  const [deleting, setDeleting] = useState<StudentGroup | undefined>();
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    try { setGroups(await groupApi.list()); }
    catch (err) { setError(err instanceof Error ? err.message : "Ошибка загрузки"); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, []);

  function openCreate() { setEditing(undefined); setFormOpen(true); }

  async function submit(payload: GroupPayload) {
    setBusy(true);
    setError("");
    try {
      if (editing) await groupApi.update(editing.id, payload);
      else await groupApi.create(payload);
      setFormOpen(false);
      await load();
    } catch (err) { setError(err instanceof Error ? err.message : "Ошибка сохранения"); }
    finally { setBusy(false); }
  }

  async function remove() {
    if (!deleting) return;
    setBusy(true);
    try { await groupApi.remove(deleting.id); setDeleting(undefined); await load(); }
    catch (err) { setError(err instanceof Error ? err.message : "Ошибка удаления"); }
    finally { setBusy(false); }
  }

  if (error && groups.length === 0) return <ErrorState message={error} onRetry={() => void load()} />;
  if (loading) return (
    <div className="space-y-4">{canCreateOrEdit && <div className="flex justify-end"><button type="button" onClick={openCreate} className="btn-primary"><Plus size={16} className="mr-2" />Создать группу</button></div>}<LoadingState /></div>
  );

  return (
    <div className="space-y-5">
      {canCreateOrEdit && <div className="flex justify-end"><button type="button" onClick={openCreate} className="btn-primary"><Plus size={16} className="mr-2" />Создать группу</button></div>}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {groups.length === 0 ? <EmptyState title="Группы не созданы" description="Создайте первую учебную группу." /> : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {groups.map((group) => (
            <div key={group.id} className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-start justify-between"><div><Link to={`/groups/${group.id}`} className="text-lg font-semibold hover:text-brand-600">{group.name}</Link><p className="mt-1 text-sm text-slate-500">{group.specialty}</p></div>{canCreateOrEdit && <div className="flex">{<button type="button" onClick={() => { setEditing(group); setFormOpen(true); }} className="rounded-md p-2 text-slate-500 hover:bg-slate-100"><Pencil size={16} /></button>}{canDelete && <button type="button" onClick={() => setDeleting(group)} className="rounded-md p-2 text-slate-500 hover:bg-red-50 hover:text-red-600"><Trash2 size={16} /></button>}</div>}</div>
              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4"><div className="flex items-center text-sm text-slate-600"><UsersRound size={16} className="mr-2 text-slate-400" />{group.student_count} из {group.max_students}</div><span className="text-sm text-slate-500">{group.course} курс</span></div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-slate-700" style={{ width: `${Math.min((group.student_count / group.max_students) * 100, 100)}%` }} /></div>
            </div>
          ))}
        </div>
      )}
      <Modal title={editing ? "Редактирование группы" : "Новая группа"} open={formOpen} onClose={() => setFormOpen(false)}>
        <GroupForm group={editing} busy={busy} error={error} onSubmit={(payload) => void submit(payload)} onCancel={() => setFormOpen(false)} />
      </Modal>
      <ConfirmDialog open={Boolean(deleting)} title="Удалить группу?" description={deleting ? `Группа ${deleting.name} будет удалена.` : ""} onClose={() => setDeleting(undefined)} onConfirm={() => void remove()} busy={busy} />
    </div>
  );
}
