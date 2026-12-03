import { api } from "../../../shared/api/axios";
import type { Student } from "../../student/model/types";
import type { GroupPayload, StudentGroup } from "../model/types";

export const groupApi = {
  list: async () =>
    (await api.get<StudentGroup[]>("/api/groups")).data,
  get: async (id: string) =>
    (await api.get<StudentGroup>(`/api/groups/${id}`)).data,
  students: async (id: string) =>
    (await api.get<Student[]>(`/api/groups/${id}/students`)).data,
  create: async (payload: GroupPayload) =>
    (await api.post<StudentGroup>("/api/groups", payload)).data,
  update: async (id: string, payload: GroupPayload) =>
    (await api.put<StudentGroup>(`/api/groups/${id}`, payload)).data,
  remove: async (id: string) =>
    api.delete(`/api/groups/${id}`),
};
