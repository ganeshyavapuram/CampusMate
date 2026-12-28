import { Injectable } from '@angular/core';

import { environment } from '../../../environments/environment';

/** Builds the address of each FastAPI back end URL. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  readonly baseUrl = environment.apiBaseUrl;

  url(path: string): string {
    return `${this.baseUrl}${path.startsWith('/') ? path : `/${path}`}`;
  }
}
