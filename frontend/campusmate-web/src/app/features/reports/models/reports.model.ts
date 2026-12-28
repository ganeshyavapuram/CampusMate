export interface WeeklyReport {
  week_start: string;
  week_end: string;
  subjects: {
    subject_name: string;
    minutes_completed: number;
    sessions_completed: number;
    sessions_planned: number;
  }[];
  assignments_due: number;
  assignments_completed: number;
  /** Null when nothing was due. */
  assignments_completed_percent: number | null;
}

export interface AttendanceRow {
  subject_name: string;
  held: number;
  attended: number;
  percentage: number | null;
  status: string;
}

export interface AssignmentsRow {
  subject_name: string;
  pending: number;
  completed: number;
  overdue: number;
}

export interface NotesRow {
  subject_name: string;
  title: string;
  uploaded_at: string;
  summary_start: string | null;
  best_score: number | null;
  best_total: number | null;
}

/** A report as it is shown: every report is one table, some with a sentence above it. */
export interface ReportTable {
  headers: string[];
  rows: (string | number)[][];
  note?: string;
}
