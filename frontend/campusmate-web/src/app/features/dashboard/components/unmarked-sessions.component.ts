import { DatePipe } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, output, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';

import { SessionActionsComponent } from '../../../shared/components/session-actions/session-actions.component';
import { StudySession } from '../../../shared/models/study-session.model';
import { StudySessionsService } from '../../../shared/services/study-sessions.service';

/** Past sessions the student never marked, or nothing at all when there are none (US-013). */
@Component({
  selector: 'app-unmarked-sessions',
  imports: [DatePipe, MatCardModule, SessionActionsComponent],
  template: `
    @if (sessions().length > 0) {
      <mat-card appearance="outlined" class="form-card" data-testid="unmarked">
        <mat-card-content>
          <h2 class="section-title">Did you finish these?</h2>
          <ul class="card-list">
            @for (session of sessions(); track session.id) {
              <li>
                <strong>{{ session.subject_name }}</strong>
                <span class="muted">
                  {{ session.scheduled_date | date: 'EEE d MMM' }} · {{ session.duration_minutes }} min
                </span>
                <app-session-actions [session]="session" [afterChange]="reload" />
              </li>
            }
          </ul>
        </mat-card-content>
      </mat-card>
    }
  `,
})
export class UnmarkedSessionsComponent implements OnInit {
  private readonly sessionsService = inject(StudySessionsService);

  /** A session was marked, so the plan and the XP may have changed. */
  readonly marked = output<void>();
  protected readonly sessions = signal<StudySession[]>([]);
  private destroyed = false;

  constructor() {
    inject(DestroyRef).onDestroy(() => (this.destroyed = true));
  }

  ngOnInit(): void {
    this.load();
  }

  protected readonly reload = (): void => {
    if (this.destroyed) return; // the student has moved on while the plan was being made
    this.load();
    this.marked.emit();
  };

  /** Extra help only, so a failure stays silent: the planner page shows the same sessions. */
  private load(): void {
    this.sessionsService.unmarked().subscribe({
      next: (sessions) => this.sessions.set(sessions),
      error: () => undefined,
    });
  }
}
