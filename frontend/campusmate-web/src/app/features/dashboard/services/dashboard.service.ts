import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { ClassSlot } from '../../../shared/models/timetable.model';

/** Everything the dashboard shows. */
@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  todaysClasses(): Observable<ClassSlot[]> {
    return this.http.get<ClassSlot[]>(this.api.url('/timetable/today'));
  }
}
