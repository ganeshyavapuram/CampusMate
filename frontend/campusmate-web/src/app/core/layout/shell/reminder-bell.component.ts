import { DatePipe } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatBadgeModule } from '@angular/material/badge';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { NavigationEnd, Router, RouterLink } from '@angular/router';
import { filter } from 'rxjs';

import { DeadlineChipComponent } from '../../../shared/components/deadline-chip/deadline-chip.component';
import { RemindersService } from '../../reminders/reminders.service';

/** A bell with the number of urgent assignments, and a menu that lists them. */
@Component({
  selector: 'app-reminder-bell',
  imports: [
    DatePipe,
    RouterLink,
    MatBadgeModule,
    MatButtonModule,
    MatIconModule,
    MatMenuModule,
    DeadlineChipComponent,
  ],
  template: `
    <button mat-icon-button type="button" [matMenuTriggerFor]="menu" [attr.aria-label]="label()" data-testid="bell">
      <mat-icon aria-hidden="true" [matBadge]="urgent().length" [matBadgeHidden]="urgent().length === 0">
        notifications
      </mat-icon>
    </button>
    <mat-menu #menu="matMenu">
      @for (assignment of urgent(); track assignment.id) {
        <a mat-menu-item routerLink="/assignments" [fragment]="assignment.id" data-testid="reminder">
          <span class="title">{{ assignment.title }}</span>
          <app-deadline-chip [assignment]="assignment" />
          <span class="due">{{ assignment.due_date | date: 'EEE d MMM' }}</span>
        </a>
      } @empty {
        <p class="none">Nothing due today or tomorrow.</p>
      }
    </mat-menu>
  `,
  styles: `
    .title {
      margin-right: 0.5rem;
    }

    .due {
      margin-left: 0.5rem;
      color: var(--mat-sys-on-surface-variant, #44474e);
    }

    .none {
      margin: 0;
      padding: 0.5rem 1rem;
    }
  `,
})
export class ReminderBellComponent {
  private readonly reminders = inject(RemindersService);

  protected readonly urgent = this.reminders.urgent;
  protected readonly label = computed(() => {
    const count = this.urgent().length;
    return count === 0 ? 'Reminders: none' : `Reminders: ${count} ${count === 1 ? 'assignment' : 'assignments'}`;
  });

  constructor() {
    this.reminders.refresh();
    // Other pages change what is due too, for example by deleting a subject.
    inject(Router)
      .events.pipe(
        filter((event) => event instanceof NavigationEnd),
        takeUntilDestroyed(),
      )
      .subscribe(() => this.reminders.refresh());
  }
}
