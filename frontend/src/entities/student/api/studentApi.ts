import { api } from "../../../shared/api/axios";
import type { Student, StudentPage, StudentPayload } from "../model/types";

export interface StudentFilters {
  search?: string;
  group_id?: string;
  course?: number;
  status?: string;
  sort?: string;
  page?: number;
  size?: number;
  include_archived?: boolean;
  archived_only?: boolean;
}

export const studentApi = {
  list: async (filters: StudentFilters) =>
    (await api.get<StudentPage>("/api/students", { params: filters })).data,
  get: async (id: string) =>
    (await api.get<Student>(`/api/students/${id}`)).data,
  create: async (payload: StudentPayload) =>
    (await api.post<Student>("/api/students", payload)).data,
  update: async (id: string, payload: StudentPayload) =>
    (await api.put<Student>(`/api/students/${id}`, payload)).data,
  remove: async (id: string) =>
    api.delete(`/api/students/${id}`),
  move: async (id: string, groupId: string | null) =>
    (await api.patch<Student>(`/api/students/${id}/group`, { group_id: groupId })).data,
  exportCsv: async (filters: Omit<StudentFilters, "page" | "size">) =>
    (await api.get("/api/students/export/csv", { params: filters, responseType: "blob" })).data as Blob,
  archive: async (id: string, reason?: string) =>
    (await api.post<Student>(`/api/students/${id}/archive`, null, { params: { reason } })).data,
  restore: async (id: string) =>
    (await api.post<Student>(`/api/students/${id}/restore`)).data,
  importExcel: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return (await api.post<{ total: number; created: number; skipped: number; errors: { row: number; error: string }[] }>(
      "/api/students/import/xlsx",
      form,
      { headers: { "Content-Type": "multipart/form-data" } },
    )).data;
  },
};
