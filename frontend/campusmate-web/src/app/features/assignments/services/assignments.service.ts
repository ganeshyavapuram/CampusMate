import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Assignment, AssignmentInput, CompletedAssignment } from '../../../shared/models/assignment.model';

/** Talks to /api/v1/assignments. */
@Injectable({ providedIn: 'root' })
export class AssignmentsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Every assignment, nearest due date first. */
  list(): Observable<Assignment[]> {
    return this.http.get<Assignment[]>(this.api.url('/assignments'));
  }

  create(input: AssignmentInput): Observable<Assignment> {
    return this.http.post<Assignment>(this.api.url('/assignments'), input);
  }

  update(id: string, input: AssignmentInput): Observable<Assignment> {
    return this.http.patch<Assignment>(this.url(id), input);
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(this.url(id));
  }

  reopen(id: string): Observable<Assignment> {
    return this.http.post<Assignment>(this.url(id, '/reopen'), null);
  }

  complete(id: string): Observable<CompletedAssignment> {
    return this.http.post<CompletedAssignment>(this.url(id, '/complete'), null);
  }

  private url(id: string, action = ''): string {
    return this.api.url(`/assignments/${encodeURIComponent(id)}${action}`);
  }
}
