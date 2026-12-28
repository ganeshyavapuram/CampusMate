import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Note, NoteDetail, QuizQuestion, QuizResult } from '../models/note.model';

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

  get(id: string): Observable<NoteDetail> {
    return this.http.get<NoteDetail>(this.url(id));
  }

  /** Returns the note with its summary. The AI is asked only if there isn't one yet. */
  summarize(id: string): Observable<NoteDetail> {
    return this.http.post<NoteDetail>(this.url(id, '/summary'), null);
  }

  /** The note's 8 questions. The AI is asked only if there is no quiz yet. */
  quiz(id: string): Observable<QuizQuestion[]> {
    return this.http.post<QuizQuestion[]>(this.url(id, '/quiz'), null);
  }

  submitQuiz(id: string, answers: (number | null)[]): Observable<QuizResult> {
    return this.http.post<QuizResult>(this.url(id, '/quiz/attempts'), { answers });
  }

  private url(id: string, path = ''): string {
    return this.api.url(`/notes/${encodeURIComponent(id)}${path}`);
  }
}
