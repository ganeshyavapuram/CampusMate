import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Dashboard } from '../models/dashboard.model';

/** Everything the dashboard shows: one request, and one more for the AI suggestion. */
@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  get(): Observable<Dashboard> {
    return this.http.get<Dashboard>(this.api.url('/dashboard'));
  }

  /** Today's AI suggestion. The first request of the day can take up to a minute. */
  suggestion(): Observable<{ text: string | null }> {
    return this.http.get<{ text: string | null }>(this.api.url('/dashboard/suggestion'));
  }
}
