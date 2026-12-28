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
}
