import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { AttendanceSummary } from '../../models/attendance.model';

/** A subject's percentage, its warning label and what to do about it (US-032, US-033). */
@Component({
  selector: 'app-attendance-status',
  imports: [DatePipe, DecimalPipe],
  template: `
    @let s = summary();
    @if (s.status === 'none') {
      <p class="muted">No classes logged yet</p>
    } @else {
      <p class="figures">
        <strong class="percentage">{{ s.percentage | number: '1.1-1' }}%</strong>
        <span class="muted">{{ s.attended }} of {{ s.total }} classes</span>
        @if (s.status === 'below') {
          <span class="chip chip-bad" data-testid="warning">Below {{ s.threshold }}%</span>
        } @else if (s.status === 'at_risk') {
          <span class="chip chip-warn" data-testid="warning">At risk</span>
        }
      </p>
      <p>
        @if (s.status === 'below') {
          Attend the next {{ s.classes_needed }} {{ s.classes_needed === 1 ? 'class' : 'classes' }}
        } @else {
          You can miss {{ s.classes_can_miss }} more {{ s.classes_can_miss === 1 ? 'class' : 'classes' }}
        }
      </p>
      @if (s.status === 'at_risk' && s.next_class_date) {
        <p class="muted">Next class: {{ s.next_class_date | date: 'EEE d MMM' }}</p>
      }
    }
  `,
  styles: `
    p {
      margin: 0.25rem 0 0;
    }

    .figures {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.25rem 0.5rem;
    }

    .percentage {
      font-size: 1.25rem;
    }
  `,
})
export class AttendanceStatusComponent {
  readonly summary = input.required<AttendanceSummary>();
}
