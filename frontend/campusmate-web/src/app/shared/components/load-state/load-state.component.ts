import { Component, input, output } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';

/** Shows a spinner while loading, a message with "Try again" after a failure, and its content otherwise. */
@Component({
  selector: 'app-load-state',
  imports: [MatButtonModule, MatProgressSpinnerModule],
  template: `
    @if (loading()) {
      <div class="state" data-testid="loading">
        <mat-progress-spinner mode="indeterminate" diameter="32" [attr.aria-label]="label()" />
      </div>
    } @else if (error()) {
      <div class="state" role="alert" data-testid="load-error">
        <p>{{ error() }}</p>
        <button mat-stroked-button type="button" (click)="retry.emit()" data-testid="retry">Try again</button>
      </div>
    } @else {
      <ng-content />
    }
  `,
})
export class LoadStateComponent {
  readonly loading = input.required<boolean>();
  readonly error = input<string | null>(null);
  readonly label = input('Loading');
  readonly retry = output<void>();
}
