export interface StudySession {
  id: string;
  subject_id: string;
  subject_name: string;
  scheduled_date: string;
  duration_minutes: number;
  status: 'planned' | 'completed' | 'missed';
  /** Still planned although its day has passed. */
  not_marked: boolean;
}
