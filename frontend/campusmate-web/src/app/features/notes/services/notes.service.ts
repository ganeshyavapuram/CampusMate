import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Note, NoteDetail } from '../models/note.model';

/** Talks to /api/v1/notes. */
@Injectable({ providedIn: 'root' })
export class NotesService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Newest first. */
  list(): Observable<Note[]> {
    return this.http.get<Note[]>(this.api.url('/notes'));
  }

  upload(subjectId: string, file: File): Observable<NoteDetail> {
    const body = new FormData();
    body.append('subject_id', subjectId);
    body.append('file', file);
    return this.http.post<NoteDetail>(this.api.url('/notes'), body);
  }
}
