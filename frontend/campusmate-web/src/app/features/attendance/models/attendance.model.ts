import { AttendanceSummary } from '../../../shared/models/attendance.model';

export interface AttendanceRecord {
  id: string;
  subject_id: string;
  date: string;
  present: boolean;
}

/** A saved record with its subject's new figures. */
export interface AttendanceChange {
  record: AttendanceRecord;
  summary: AttendanceSummary;
}
