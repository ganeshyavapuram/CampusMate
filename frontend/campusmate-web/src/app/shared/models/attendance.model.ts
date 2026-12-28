/** One subject's attendance, worked out by the back end. Nothing here is recalculated in the browser. */
export interface AttendanceSummary {
  subject_id: string;
  subject_name: string;
  attended: number;
  total: number;
  percentage: number | null;
  classes_needed: number;
  classes_can_miss: number;
  status: 'none' | 'ok' | 'at_risk' | 'below';
  threshold: number;
  /** Set for an at-risk subject that has a class in the timetable. */
  next_class_date: string | null;
}
