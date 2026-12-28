import { formatDate } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Injectable, LOCALE_ID, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { AssignmentsRow, AttendanceRow, NotesRow, ReportTable, WeeklyReport } from '../models/reports.model';

export type ReportName = 'weekly' | 'attendance' | 'assignments' | 'notes';
export type ReportFilter = Partial<{ week_start: string; subject_id: string }>;

const NONE = '–';

/** The four reports, /api/v1/reports, as tables for the screen or as CSV files. */
@Injectable({ providedIn: 'root' })
export class ReportsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);
  private readonly locale = inject(LOCALE_ID);

  table(name: ReportName, filter: ReportFilter): Observable<ReportTable> {
    switch (name) {
      case 'weekly':
        return this.get<WeeklyReport>(name, filter).pipe(map(weeklyTable));
      case 'attendance':
        return this.get<AttendanceRow[]>(name, filter).pipe(
          map((rows) => ({
            headers: ['Subject', 'Classes held', 'Attended', 'Percentage', 'Status'],
            rows: rows.map((r) => [r.subject_name, r.held, r.attended, r.percentage === null ? '–' : `${r.percentage.toFixed(1)}%`, r.status]),
          })),
        );
      case 'assignments':
        return this.get<AssignmentsRow[]>(name, filter).pipe(
          map((rows) => ({
            headers: ['Subject', 'Pending', 'Completed', 'Overdue'],
            rows: rows.map((r) => [r.subject_name, r.pending, r.completed, r.overdue]),
            note: 'Overdue assignments are also counted as pending.',
          })),
        );
      case 'notes':
        return this.get<NotesRow[]>(name, filter).pipe(
          map((rows) => ({
            headers: ['Subject', 'Title', 'Uploaded', 'Summary', 'Best score'],
            rows: rows.map((r) => [
              r.subject_name,
              r.title,
              formatDate(r.uploaded_at, 'd MMM y', this.locale),
              r.summary_start ?? NONE,
              r.best_score === null ? NONE : `${r.best_score} / ${r.best_total}`,
            ]),
          })),
        );
    }
  }

  csv(name: ReportName, filter: ReportFilter): Observable<Blob> {
    return this.http.get(this.api.url(`/reports/${name}`), {
      params: { ...filter, format: 'csv' },
      responseType: 'blob',
    });
  }

  private get<T>(name: ReportName, params: ReportFilter): Observable<T> {
    return this.http.get<T>(this.api.url(`/reports/${name}`), { params });
  }
}

function weeklyTable(report: WeeklyReport): ReportTable {
  const { assignments_due: due, assignments_completed: done } = report;
  return {
    headers: ['Subject', 'Minutes studied', 'Sessions completed'],
    rows: report.subjects.map((s) => [
      s.subject_name,
      s.minutes_completed,
      `${s.sessions_completed} of ${s.sessions_planned}`,
    ]),
    note:
      due === 0
        ? 'No assignments were due this week.'
        : `Assignments due this week: ${due}. Completed: ${done} (${percent(report.assignments_completed_percent)}).`,
  };
}

function percent(value: number | null): string {
  return value === null ? NONE : `${value}%`;
}
