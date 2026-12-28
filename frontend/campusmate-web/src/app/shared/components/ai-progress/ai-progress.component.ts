import { Component, input } from '@angular/core';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';

/** Shown while the AI works, which can take up to a minute (US-016). */
@Component({
  selector: 'app-ai-progress',
  imports: [MatProgressSpinnerModule],
  template: `
    <div class="state" role="status" data-testid="ai-progress">
      <mat-progress-spinner mode="indeterminate" diameter="40" aria-hidden="true" />
      <p>{{ label() }}</p>
      <p>This can take up to a minute.</p>
    </div>
  `,
})
export class AiProgressComponent {
  readonly label = input.required<string>();
}
