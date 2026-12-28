import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../core/http/api.service';
import { StudySession } from '../models/study-session.model';

/** The student's study sessions, /api/v1/planner/sessions. */
@Injectable({ providedIn: 'root' })
export class StudySessionsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Every session, by date. */
  list(): Observable<StudySession[]> {
    return this.http.get<StudySession[]>(this.api.url('/planner/sessions'));
  }
}
