import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiService } from '../../../core/http/api.service';
import { Rewards } from '../models/rewards.model';

/** The student's XP, level, streak and all badges, /api/v1/rewards. */
@Injectable({ providedIn: 'root' })
export class RewardsService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);

  get(): Observable<Rewards> {
    return this.http.get<Rewards>(this.api.url('/rewards'));
  }
}
