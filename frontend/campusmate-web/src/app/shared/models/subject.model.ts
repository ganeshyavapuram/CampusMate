/** A subject as the back end returns it. exam_date is a calendar date, "YYYY-MM-DD". */
export interface Subject {
  id: string;
  name: string;
  is_weak_subject: boolean;
  exam_date: string | null;
}

/** Body for adding or editing a subject. A null exam_date clears it. */
export interface SubjectInput {
  name: string;
  is_weak_subject: boolean;
  exam_date: string | null;
}

/** What deleting a subject would also remove (US-005). */
export interface SubjectDeletePreview {
  assignments: number;
  notes: number;
  study_sessions: number;
  attendance_records: number;
}
