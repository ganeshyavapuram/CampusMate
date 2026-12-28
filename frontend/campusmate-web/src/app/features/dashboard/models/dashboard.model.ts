import { Assignment } from '../../../shared/models/assignment.model';
import { AttendanceSummary } from '../../../shared/models/attendance.model';
import { ClassSlot } from '../../../shared/models/timetable.model';

/** The whole dashboard, as GET /dashboard returns it. Lists arrive already sorted. */
export interface Dashboard {
  name: string;
  today: string;
  todays_classes: ClassSlot[];
  todays_sessions: SessionBrief[];
  pending_assignments: Assignment[];
  upcoming_exams: UpcomingExam[];
  attendance: AttendanceSummary[];
  rewards: { xp_total: number; level: number; xp_in_level: number; xp_per_level: number; current_streak: number };
}

export interface SessionBrief {
  id: string;
  subject_id: string;
  subject_name: string;
  scheduled_date: string;
  duration_minutes: number;
}

export interface UpcomingExam {
  subject_id: string;
  subject_name: string;
  exam_date: string;
  days_left: number;
}
