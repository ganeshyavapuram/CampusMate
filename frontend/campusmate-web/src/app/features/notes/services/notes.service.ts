import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Note, NoteDetail, QuizHistory, QuizQuestion, QuizResult } from '../models/note.model';

/** Talks to /api/v1/notes. */
@Injectable({ providedIn: 'root' })
export class NotesService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  /** Newest first; for one subject, or with `search` anywhere in the title, if given. */
  list(subjectId = '', search = ''): Observable<Note[]> {
    const params: Record<string, string> = {};
    if (subjectId) params['subject_id'] = subjectId;
    if (search) params['q'] = search;
    return this.http.get<Note[]>(this.api.url('/notes'), { params });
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

  rename(id: string, title: string): Observable<NoteDetail> {
    return this.http.patch<NoteDetail>(this.url(id), { title });
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(this.url(id));
  }

  /** Replaces the summary. If it fails, the old one is unchanged. */
  regenerateSummary(id: string): Observable<NoteDetail> {
    return this.http.post<NoteDetail>(this.url(id, '/summary/regenerate'), null);
  }

  /** Replaces the quiz. Past attempts are kept. */
  regenerateQuiz(id: string): Observable<QuizQuestion[]> {
    return this.http.post<QuizQuestion[]>(this.url(id, '/quiz/regenerate'), null);
  }

  quizHistory(id: string): Observable<QuizHistory> {
    return this.http.get<QuizHistory>(this.url(id, '/quiz/attempts'));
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
