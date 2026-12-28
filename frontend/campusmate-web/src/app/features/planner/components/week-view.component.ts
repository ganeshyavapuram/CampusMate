import { DatePipe } from '@angular/common';
import { Component, computed, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

import { SessionActionsComponent } from '../../../shared/components/session-actions/session-actions.component';
import { SessionStatusComponent } from '../../../shared/components/session-status/session-status.component';
import { StudySession } from '../../../shared/models/study-session.model';
import { addDays, dateKey, localToday, mondayOf } from '../../../shared/utils/dates';

/** One week of study sessions, Monday to Sunday, with buttons to the weeks around it (US-012). */
@Component({
  selector: 'app-week-view',
  imports: [DatePipe, MatButtonModule, MatIconModule, SessionActionsComponent, SessionStatusComponent],
  template: `
    <div class="week-nav">
      <button mat-icon-button type="button" aria-label="Previous week" (click)="move(-7)" data-testid="previous-week">
        <mat-icon>chevron_left</mat-icon>
      </button>
      <strong aria-live="polite" data-testid="week-label">
        {{ monday() | date: 'd MMM' }} – {{ sunday() | date: 'd MMM y' }}
      </strong>
      <button mat-icon-button type="button" aria-label="Next week" (click)="move(7)" data-testid="next-week">
        <mat-icon>chevron_right</mat-icon>
      </button>
      @if (!isThisWeek()) {
        <button mat-button type="button" (click)="showToday()" data-testid="this-week">This week</button>
      }
    </div>

    <div class="week">
      @for (day of days(); track day.key) {
        <section
          [class.today]="day.key === today"
          [attr.aria-current]="day.key === today ? 'date' : null"
          data-testid="day"
        >
          <h3>
            {{ day.date | date: 'EEE d MMM' }}
            @if (day.key === today) {
              <span class="today-label">Today</span>
            }
          </h3>
          @for (session of day.sessions; track session.id) {
            <div class="session" data-testid="session">
              <strong>{{ session.subject_name }}</strong>
              <span class="muted">{{ session.duration_minutes }} min</span>
              <app-session-status [session]="session" />
              <app-session-actions [session]="session" [afterChange]="afterChange()" />
            </div>
          } @empty {
            <p class="muted none">Nothing planned</p>
          }
        </section>
      }
    </div>
  `,
  styleUrl: './week-view.component.css',
})
export class WeekViewComponent {
  readonly sessions = input.required<StudySession[]>();
  readonly afterChange = input.required<() => void>();

  protected readonly today = localToday();
  protected readonly monday = signal(mondayOf(new Date()));
  protected readonly sunday = computed(() => addDays(this.monday(), 6));
  protected readonly isThisWeek = computed(() => dateKey(this.monday()) === dateKey(mondayOf(new Date())));
  protected readonly days = computed(() =>
    Array.from({ length: 7 }, (_, i) => {
      const date = addDays(this.monday(), i);
      const key = dateKey(date);
      return { date, key, sessions: this.sessions().filter((session) => session.scheduled_date === key) };
    }),
  );

  protected move(days: number): void {
    this.monday.update((monday) => addDays(monday, days));
  }

  protected showToday(): void {
    this.monday.set(mondayOf(new Date()));
  }
}
