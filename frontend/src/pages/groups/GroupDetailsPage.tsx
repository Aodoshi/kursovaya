import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { groupApi } from "../../entities/group/api/groupApi";
import type { StudentGroup } from "../../entities/group/model/types";
import type { Student } from "../../entities/student/model/types";
import { EmptyState, ErrorState, LoadingState } from "../../shared/ui/State";

export function GroupDetailsPage() {
  const { id } = useParams();
  const [group, setGroup] = useState<StudentGroup | null>(null);
  const [students, setStudents] = useState<Student[]>([]);
  const [error, setError] = useState("");

  async function load() {
    if (!id) return;
    setError("");
    try {
      const [groupData, studentData] = await Promise.all([groupApi.get(id), groupApi.students(id)]);
      setGroup(groupData);
      setStudents(studentData);
    } catch (err) { setError(err instanceof Error ? err.message : "Ошибка загрузки"); }
  }

  useEffect(() => { void load(); }, [id]);
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!group) return <LoadingState />;

  return (
    <div className="space-y-5">
      <Link to="/groups" className="inline-flex items-center text-sm text-slate-600 hover:text-slate-900"><ArrowLeft size={16} className="mr-2" />К списку групп</Link>
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs uppercase text-slate-500">Учебная группа</p><h2 className="mt-1 text-xl font-semibold">{group.name}</h2><p className="mt-1 text-sm text-slate-500">{group.specialty}</p></div><div className="text-right text-sm"><p className="font-medium">{group.student_count} из {group.max_students}</p><p className="mt-1 text-slate-500">{group.course} курс · поступление {group.enrollment_year}</p></div></div>
      </div>
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-4"><h2 className="font-semibold">Состав группы</h2></div>
        {students.length ? <div className="divide-y divide-slate-100">{students.map((student) => <Link key={student.id} to={`/students/${student.id}`} className="flex items-center justify-between px-5 py-3.5 hover:bg-slate-50"><div><p className="text-sm font-medium">{student.last_name} {student.first_name} {student.middle_name ?? ""}</p><p className="mt-0.5 text-xs text-slate-500">{student.email}</p></div><span className="text-xs text-slate-500">{student.status}</span></Link>)}</div> : <div className="p-5"><EmptyState title="В группе нет студентов" description="Переведите студента в эту группу." /></div>}
      </section>
    </div>
  );
}
