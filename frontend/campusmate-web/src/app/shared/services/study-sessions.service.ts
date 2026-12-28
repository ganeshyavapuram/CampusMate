import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../core/http/api.service';
import { CompletionReward } from '../models/reward.model';
import { StudySession } from '../models/study-session.model';

export interface MissedResult {
  session: StudySession;
  replanned: boolean;
  message: string | null;
}

/** The student's study sessions, /api/v1/planner/sessions. */
@Injectable({ providedIn: 'root' })
export class StudySessionsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Every session, by date. */
  list(): Observable<StudySession[]> {
    return this.http.get<StudySession[]>(this.api.url('/planner/sessions'));
  }

  /** Sessions from past days that were never marked. */
  unmarked(): Observable<StudySession[]> {
    return this.http.get<StudySession[]>(this.api.url('/planner/unmarked'));
  }

  complete(id: string): Observable<StudySession & { reward: CompletionReward }> {
    return this.http.post<StudySession & { reward: CompletionReward }>(this.url(id, 'complete'), null);
  }

  /** Marks it missed and re-plans the rest. If only the re-plan fails, `replanned` is false. */
  miss(id: string): Observable<MissedResult> {
    return this.http.post<MissedResult>(this.url(id, 'missed'), null);
  }

  private url(id: string, action: string): string {
    return this.api.url(`/planner/sessions/${encodeURIComponent(id)}/${action}`);
  }
}
