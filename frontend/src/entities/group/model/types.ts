export interface StudentGroup {
  id: string;
  name: string;
  specialty: string;
  course: number;
  enrollment_year: number;
  max_students: number;
  student_count: number;
}

export type GroupPayload = Omit<StudentGroup, "id" | "student_count">;
