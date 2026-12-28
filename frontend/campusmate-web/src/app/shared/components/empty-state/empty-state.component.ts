import { Component, input } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';

/** What a page shows instead of an empty list: an icon and one line, given as content. */
@Component({
  selector: 'app-empty-state',
  imports: [MatIconModule],
  template: `
    <div class="state">
      <!-- fontIcon draws the icon without adding its name to the text that screen readers read. -->
      <mat-icon [fontIcon]="icon()" aria-hidden="true" />
      <p><ng-content /></p>
    </div>
  `,
  styles: `
    :host {
      display: block;
    }

    mat-icon {
      box-sizing: content-box;
      width: 2.25rem;
      height: 2.25rem;
      padding: 0.875rem;
      border-radius: var(--cm-radius);
      background: var(--mat-sys-secondary-container);
      color: var(--mat-sys-on-secondary-container);
      font-size: 2.25rem;
      transform: rotate(-4deg);
    }
  `,
})
export class EmptyStateComponent {
  readonly icon = input.required<string>();
}
