import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { StudySession } from '../../../shared/models/study-session.model';
import { PlanRequest } from '../components/plan-form.component';

/** Makes study plans with the AI. Each call returns every session, or fails and leaves the plan as it was. */
@Injectable({ providedIn: 'root' })
export class PlannerService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  generate(request: PlanRequest): Observable<StudySession[]> {
    return this.http.post<StudySession[]>(this.api.url('/planner/generate'), request);
  }

  /** How many planned sessions a regenerate would replace. */
  regeneratePreview(): Observable<{ sessions_to_replace: number }> {
    return this.http.get<{ sessions_to_replace: number }>(this.api.url('/planner/regenerate-preview'));
  }

  /** Uses the current subjects and the saved study hours. */
  regenerate(): Observable<StudySession[]> {
    return this.http.post<StudySession[]>(this.api.url('/planner/regenerate'), null);
  }
}
