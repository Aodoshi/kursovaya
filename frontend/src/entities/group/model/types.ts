export interface StudentGroup {
  id: string;
  name: string;
  specialty: string;
  course: number;
  enrollment_year: number;
  max_students: number;
  student_count: number;
  department_id: string | null;
}

export type GroupPayload = Omit<StudentGroup, "id" | "student_count">;
