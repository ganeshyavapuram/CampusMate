import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../http/api.service';

export interface Profile {
  name: string;
  email: string;
  /** Null until the student has chosen it. */
  daily_study_hours: number | null;
  time_zone: string;
}

export type ProfileChanges = Partial<{ name: string; daily_study_hours: number; time_zone: string }>;

/** The signed-in student's own profile, /api/v1/users/me. */
@Injectable({ providedIn: 'root' })
export class UserService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  profile(): Observable<Profile> {
    return this.http.get<Profile>(this.api.url('/users/me'));
  }

  /** Changes only the fields given. */
  update(changes: ProfileChanges): Observable<Profile> {
    return this.http.patch<Profile>(this.api.url('/users/me'), changes);
  }

  /** Permanently deletes the student and everything they saved. */
  deleteAccount(): Observable<void> {
    return this.http.delete<void>(this.api.url('/users/me'));
  }
}
