import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

export interface HealthResponse {
  status: string;
}

export interface MeResponse {
  uid: string;
  name: string;
  email: string;
}

/** Base URL and shared helpers for talking to the FastAPI back end. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  readonly baseUrl = environment.apiBaseUrl;

  url(path: string): string {
    return `${this.baseUrl}${path.startsWith('/') ? path : `/${path}`}`;
  }

  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(this.url('/health'));
  }

  /** The signed-in student, as verified by the back end. Creates their records on first sign-in. */
  me(): Observable<MeResponse> {
    return this.http.get<MeResponse>(this.url('/me'));
  }
}
