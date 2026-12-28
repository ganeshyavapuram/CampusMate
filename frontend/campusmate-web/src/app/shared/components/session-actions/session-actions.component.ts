import { Component, computed, inject, input } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';

import { StudySession } from '../../models/study-session.model';
import { SessionMarkingService } from '../../services/session-marking.service';
import { localToday } from '../../utils/dates';

/** Completed and Missed buttons for a planned session whose day has come (US-013, US-014). */
@Component({
  selector: 'app-session-actions',
  imports: [MatButtonModule],
  template: `
    @if (canMark()) {
      <span class="buttons">
        <button
          mat-stroked-button
          type="button"
          [disabled]="busy()"
          [attr.aria-label]="'Mark ' + session().subject_name + ' completed'"
          (click)="marking.complete(session(), notify)"
          data-testid="mark-completed"
        >
          Completed
        </button>
        <button
          mat-button
          type="button"
          [disabled]="busy()"
          [attr.aria-label]="'Mark ' + session().subject_name + ' missed'"
          (click)="marking.miss(session(), notify)"
          data-testid="mark-missed"
        >
          {{ marking.replanning() === session().id ? 'Re-planning…' : 'Missed' }}
        </button>
      </span>
    }
  `,
  styles: `
    .buttons {
      display: inline-flex;
      flex-wrap: wrap;
      gap: 0.25rem;
    }
  `,
})
export class SessionActionsComponent {
  protected readonly marking = inject(SessionMarkingService);

  readonly session = input.required<StudySession>();
  /** Called after a change, so the page can load its sessions again. */
  readonly afterChange = input.required<() => void>();

  protected readonly canMark = computed(
    () => this.session().status === 'planned' && this.session().scheduled_date <= localToday(),
  );
  protected readonly busy = computed(() => this.marking.busy().has(this.session().id));
  protected readonly notify = () => this.afterChange()();
}
