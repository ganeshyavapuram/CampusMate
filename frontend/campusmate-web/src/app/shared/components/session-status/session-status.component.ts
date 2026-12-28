import { Component, computed, input } from '@angular/core';

import { StudySession } from '../../models/study-session.model';

const LABELS = {
  planned: { text: 'Planned', css: 'chip' },
  completed: { text: 'Done', css: 'chip chip-good' },
  missed: { text: 'Missed', css: 'chip chip-bad' },
  notMarked: { text: 'Not marked', css: 'chip chip-warn' },
};

/** A session's status as a coloured label with text (US-012, US-013). */
@Component({
  selector: 'app-session-status',
  template: `<span [class]="label().css" data-testid="session-status">{{ label().text }}</span>`,
})
export class SessionStatusComponent {
  readonly session = input.required<StudySession>();
  protected readonly label = computed(() => LABELS[this.session().not_marked ? 'notMarked' : this.session().status]);
}
