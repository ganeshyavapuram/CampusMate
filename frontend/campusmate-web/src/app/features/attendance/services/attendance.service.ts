import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { AttendanceSummary } from '../../../shared/models/attendance.model';
import { AttendanceChange, AttendanceRecord } from '../models/attendance.model';

/** Talks to /api/v1/attendance. */
@Injectable({ providedIn: 'root' })
export class AttendanceService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  summary(): Observable<AttendanceSummary[]> {
    return this.http.get<AttendanceSummary[]>(this.api.url('/attendance/summary'));
  }

  record(entry: Omit<AttendanceRecord, 'id'>): Observable<AttendanceChange> {
    return this.http.post<AttendanceChange>(this.api.url('/attendance'), entry);
  }

  /** One subject's records, newest first. */
  records(subjectId: string): Observable<AttendanceRecord[]> {
    return this.http.get<AttendanceRecord[]>(this.api.url('/attendance'), { params: { subject_id: subjectId } });
  }

  update(id: string, present: boolean): Observable<AttendanceChange> {
    return this.http.patch<AttendanceChange>(this.api.url(`/attendance/${encodeURIComponent(id)}`), { present });
  }

  /** Returns the subject's new figures. */
  delete(id: string): Observable<AttendanceSummary> {
    return this.http.delete<AttendanceSummary>(this.api.url(`/attendance/${encodeURIComponent(id)}`));
  }
}
