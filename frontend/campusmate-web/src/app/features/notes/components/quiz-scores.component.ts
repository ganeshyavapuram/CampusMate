import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, input, signal } from '@angular/core';

import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { QuizHistory } from '../models/note.model';
import { NotesService } from '../services/notes.service';

/** A note's quiz attempts, newest first, with the best one on top (US-020). */
@Component({
  selector: 'app-quiz-scores',
  imports: [DatePipe, LoadStateComponent],
  template: `
    <app-load-state [loading]="!history() && !error()" [error]="error()" label="Loading scores" (retry)="load()">
      @if (history(); as h) {
        @if (h.best) {
          <p data-testid="best">
            Best score: <strong>{{ h.best.score }} / {{ h.best.total }}</strong>
          </p>
          <ul class="card-list">
            @for (attempt of h.attempts; track attempt.id) {
              <li data-testid="attempt">
                <span>{{ attempt.score }} / {{ attempt.total }}</span>
                <span class="muted">{{ attempt.taken_at | date: 'd MMM y, HH:mm' }}</span>
              </li>
            }
          </ul>
        } @else {
          <p class="muted" data-testid="no-attempts">No attempts yet</p>
        }
      }
    </app-load-state>
  `,
})
export class QuizScoresComponent implements OnInit {
  private readonly notesService = inject(NotesService);

  readonly noteId = input.required<string>();
  protected readonly history = signal<QuizHistory | null>(null);
  protected readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.error.set(null);
    this.notesService.quizHistory(this.noteId()).subscribe({
      next: (history) => this.history.set(history),
      error: (error) => this.error.set(apiErrorMessage(error, "Couldn't load your scores. Please try again.")),
    });
  }
}
