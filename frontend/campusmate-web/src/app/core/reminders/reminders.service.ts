import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';

import { Assignment } from '../../shared/models/assignment.model';
import { ApiService } from '../http/api.service';

/** The assignments the toolbar bell reminds about: pending, and due soon or overdue (US-029, ADR-019). */
@Injectable({ providedIn: 'root' })
export class RemindersService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(ApiService);
  private readonly items = signal<Assignment[]>([]);

  readonly urgent = this.items.asReadonly();

  /** A failure keeps the last known list: a reminder isn't worth an error message. */
  refresh(): void {
    this.http
      .get<Assignment[]>(this.api.url('/assignments'), { params: { status: 'pending' } })
      .subscribe({ next: (assignments) => this.show(assignments), error: () => undefined });
  }

  /** For a page that has just loaded the assignments itself. */
  show(assignments: Assignment[]): void {
    this.items.set(assignments.filter((a) => a.is_due_soon || a.is_overdue));
  }
}
