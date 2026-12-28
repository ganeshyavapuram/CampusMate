import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ClassSlot } from '../../../shared/models/timetable.model';

/** Today's classes in time order, or a link to the timetable when there are none (US-007). */
@Component({
  selector: 'app-todays-classes',
  imports: [RouterLink],
  template: `
    <ul class="card-list">
      @for (slot of slots(); track slot.id) {
        <li data-testid="class">
          <strong>{{ slot.subject_name }}</strong>
          <span class="muted">{{ slot.start_time }} – {{ slot.end_time }}</span>
        </li>
      } @empty {
        <li class="muted" data-testid="no-classes">
          No classes today. <a routerLink="/timetable">Open your timetable</a>
        </li>
      }
    </ul>
  `,
})
export class TodaysClassesComponent {
  readonly slots = input.required<ClassSlot[]>();
}
