import { Component, OnInit, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';

import { DashboardService } from '../services/dashboard.service';

/**
 * Today's AI study suggestion (US-009). It has its own request, so the rest of the dashboard never waits for
 * the AI, and a failure only changes this card.
 */
@Component({
  selector: 'app-daily-suggestion',
  imports: [MatCardModule, MatIconModule],
  template: `
    @if (state() !== 'none') {
      <mat-card appearance="outlined" class="form-card">
        <mat-card-content class="content" aria-live="polite" data-testid="suggestion">
          <mat-icon aria-hidden="true">lightbulb</mat-icon>
          @switch (state()) {
            @case ('loading') {
              <span class="muted">Thinking of a suggestion for today…</span>
            }
            @case ('failed') {
              <span class="muted">Suggestion unavailable. Your dashboard works as usual.</span>
            }
            @default {
              <span>{{ text() }}</span>
            }
          }
        </mat-card-content>
      </mat-card>
    }
  `,
  styles: `
    .content {
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }

    mat-icon {
      flex-shrink: 0;
    }
  `,
})
export class DailySuggestionComponent implements OnInit {
  private readonly dashboard = inject(DashboardService);

  protected readonly text = signal<string | null>(null);
  protected readonly state = signal<'loading' | 'ready' | 'failed' | 'none'>('loading');

  ngOnInit(): void {
    this.dashboard.suggestion().subscribe({
      next: ({ text }) => {
        this.text.set(text);
        this.state.set(text ? 'ready' : 'none');
      },
      error: () => this.state.set('failed'),
    });
  }
}
