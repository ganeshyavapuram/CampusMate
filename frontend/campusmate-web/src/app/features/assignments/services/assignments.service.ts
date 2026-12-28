import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Assignment } from '../models/assignment.model';

/** Talks to /api/v1/assignments. */
@Injectable({ providedIn: 'root' })
export class AssignmentsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Every assignment, nearest due date first. */
  list(): Observable<Assignment[]> {
    return this.http.get<Assignment[]>(this.api.url('/assignments'));
  }
}
