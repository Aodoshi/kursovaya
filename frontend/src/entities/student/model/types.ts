export type StudentStatus = "обучается" | "отчислен" | "академический отпуск" | "выпускник";

export interface Student {
  id: string;
  last_name: string;
  first_name: string;
  middle_name: string | null;
  birth_date: string;
  gender: "мужской" | "женский";
  phone: string;
  email: string;
  address: string;
  enrollment_date: string;
  specialty: string;
  group_id: string | null;
  status: StudentStatus;
  is_archived: boolean;
  archived_at: string | null;
  archive_reason: string | null;
}

export type StudentPayload = Omit<Student, "id" | "is_archived" | "archived_at" | "archive_reason">;

export interface StudentPage {
  items: Student[];
  total: number;
  page: number;
  size: number;
  pages: number;
}
