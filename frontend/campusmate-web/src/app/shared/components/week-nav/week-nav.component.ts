import { DatePipe } from '@angular/common';
import { Component, computed, model } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

import { addDays, dateKey, mondayOf } from '../../utils/dates';

/** Shows a Monday-to-Sunday week, with buttons to the weeks around it and back to this one. */
@Component({
  selector: 'app-week-nav',
  imports: [DatePipe, MatButtonModule, MatIconModule],
  template: `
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
      <button mat-button type="button" (click)="showThisWeek()" data-testid="this-week">This week</button>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.25rem;
      margin-bottom: 0.75rem;
    }
  `,
})
export class WeekNavComponent {
  readonly monday = model.required<Date>();

  protected readonly sunday = computed(() => addDays(this.monday(), 6));
  protected readonly isThisWeek = computed(() => dateKey(this.monday()) === dateKey(mondayOf(new Date())));

  protected move(days: number): void {
    this.monday.update((monday) => addDays(monday, days));
  }

  protected showThisWeek(): void {
    this.monday.set(mondayOf(new Date()));
  }
}
