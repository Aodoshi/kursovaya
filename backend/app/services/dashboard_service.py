from collections import Counter

from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.models.user import User, UserRole
from uuid import UUID


class DashboardService:
    def __init__(self, student_repository: StudentRepository, group_repository: GroupRepository):
        self.students = student_repository
        self.groups = group_repository

    def get(self, user: User | None = None) -> dict:
        all_students = [student for student in self.students.list() if not student.is_archived]
        all_groups = self.groups.list()
        if user is not None and user.role == UserRole.head:
            groups = [group for group in all_groups if user.department_id and group.department_id == user.department_id]
            group_ids = {str(group.id) for group in groups}
            students = [student for student in all_students if str(student.group_id) in group_ids]
        elif user is not None and user.role == UserRole.curator:
            groups = [group for group in all_groups if user.group_id and str(group.id) == user.group_id]
            students = [student for student in all_students if student.group_id == user.group_id]
        else:
            groups = all_groups
            students = all_students
        course_counts: Counter[int] = Counter()
        status_counts: Counter[str] = Counter()

        for student in students:
            status_counts[student.status] += 1
            group = next((item for item in groups if str(item.id) == str(student.group_id)), None)
            if group:
                course_counts[group.course] += 1

        recent = sorted(students, key=lambda item: item.enrollment_date, reverse=True)[:5]
        return {
            "student_count": len(students),
            "group_count": len(groups),
            "course_distribution": [
                {"course": course, "count": course_counts[course]}
                for course in sorted(course_counts)
            ],
            "status_distribution": [
                {"status": status, "count": count}
                for status, count in status_counts.items()
            ],
            "recent_students": [
                {
                    "id": str(student.id),
                    "full_name": student.full_name,
                    "enrollment_date": student.enrollment_date.isoformat(),
                    "status": student.status,
                    "group_id": student.group_id,
                }
                for student in recent
            ],
        }
