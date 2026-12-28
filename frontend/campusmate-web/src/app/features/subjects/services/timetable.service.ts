import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { ClassSlot } from '../../../shared/models/timetable.model';

export type ClassSlotInput = Omit<ClassSlot, 'id' | 'subject_name'>;

/** Talks to /api/v1/timetable. */
@Injectable({ providedIn: 'root' })
export class TimetableService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** The whole week, by day and start time. */
  list(): Observable<ClassSlot[]> {
    return this.http.get<ClassSlot[]>(this.api.url('/timetable'));
  }

  create(slot: ClassSlotInput): Observable<ClassSlot> {
    return this.http.post<ClassSlot>(this.api.url('/timetable'), slot);
  }

  update(id: string, slot: ClassSlotInput): Observable<ClassSlot> {
    return this.http.patch<ClassSlot>(this.api.url(`/timetable/${encodeURIComponent(id)}`), slot);
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(this.api.url(`/timetable/${encodeURIComponent(id)}`));
  }
}
