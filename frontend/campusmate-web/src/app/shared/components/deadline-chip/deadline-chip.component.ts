import { Component, input } from '@angular/core';

/** "Overdue" or "Due soon", or nothing. The back end decides which (US-027, US-028). */
@Component({
  selector: 'app-deadline-chip',
  template: `
    @if (assignment().is_overdue) {
      <span class="chip chip-bad" data-testid="overdue">Overdue</span>
    } @else if (assignment().is_due_soon) {
      <span class="chip chip-warn" data-testid="due-soon">Due soon</span>
    }
  `,
})
export class DeadlineChipComponent {
  readonly assignment = input.required<{ is_overdue: boolean; is_due_soon: boolean }>();
}
