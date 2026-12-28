import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Subject, SubjectDeletePreview, SubjectInput } from '../models/subject.model';

/** Talks to /api/v1/subjects (SUBJ-01, SUBJ-03). */
@Injectable({ providedIn: 'root' })
export class SubjectsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  list(): Observable<Subject[]> {
    return this.http.get<Subject[]>(this.api.url('/subjects'));
  }

  create(input: SubjectInput): Observable<Subject> {
    return this.http.post<Subject>(this.api.url('/subjects'), input);
  }

  update(id: string, input: SubjectInput): Observable<Subject> {
    return this.http.patch<Subject>(this.api.url(`/subjects/${encodeURIComponent(id)}`), input);
  }

  deletePreview(id: string): Observable<SubjectDeletePreview> {
    return this.http.get<SubjectDeletePreview>(this.api.url(`/subjects/${encodeURIComponent(id)}/delete-preview`));
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(this.api.url(`/subjects/${encodeURIComponent(id)}`));
  }
}
