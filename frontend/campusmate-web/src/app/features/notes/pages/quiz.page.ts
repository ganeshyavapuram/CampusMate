import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatRadioModule } from '@angular/material/radio';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';

import { AiProgressComponent } from '../../../shared/components/ai-progress/ai-progress.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { rewardText } from '../../../shared/utils/rewards';
import { QuizQuestion, QuizResult } from '../models/note.model';
import { NotesService } from '../services/notes.service';

/** A note's quiz, one question at a time. The answers arrive only after it is submitted (US-018, US-019). */
@Component({
  selector: 'app-quiz-page',
  imports: [
    RouterLink,
    MatButtonModule,
    MatCardModule,
    MatProgressBarModule,
    MatRadioModule,
    AiProgressComponent,
  ],
  templateUrl: './quiz.page.html',
  styleUrl: './quiz.page.css',
})
export class QuizPage implements OnInit {
  private readonly notesService = inject(NotesService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);

  /** The note's id, from the address /notes/:id/quiz. */
  readonly id = input.required<string>();

  protected readonly questions = signal<QuizQuestion[]>([]);
  /** The chosen option of each question, or null. */
  protected readonly answers = signal<(number | null)[]>([]);
  protected readonly index = signal(0);
  protected readonly current = computed(() => this.questions()[this.index()]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly submitting = signal(false);
  protected readonly submitError = signal<string | null>(null);
  protected readonly result = signal<QuizResult | null>(null);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set(null);
    this.notesService.quiz(this.id()).subscribe({
      next: (questions) => {
        this.questions.set(questions);
        this.restart();
        this.loading.set(false);
      },
      error: (error) => {
        this.error.set(apiErrorMessage(error, "Couldn't get the quiz. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected restart(): void {
    this.answers.set(this.questions().map(() => null));
    this.index.set(0);
    this.result.set(null);
    this.submitError.set(null);
  }

  protected choose(option: number): void {
    this.answers.update((answers) => answers.map((answer, i) => (i === this.index() ? option : answer)));
  }

  protected move(step: number): void {
    this.index.update((index) => index + step);
  }

  protected submit(): void {
    const open = this.answers().filter((answer) => answer === null).length;
    if (open === 0) {
      this.send();
      return;
    }
    const data: ConfirmDialogData = {
      title: 'Submit the quiz?',
      message: [`${open} ${open === 1 ? 'question is' : 'questions are'} not answered and will count as wrong.`],
      confirmLabel: 'Submit anyway',
    };
    this.dialog
      .open(ConfirmDialogComponent, { data, width: '440px' })
      .afterClosed()
      .subscribe((confirmed) => {
        if (confirmed === true) this.send();
      });
  }

  private send(): void {
    this.submitting.set(true);
    this.submitError.set(null);
    this.notesService.submitQuiz(this.id(), this.answers()).subscribe({
      next: (result) => {
        this.submitting.set(false);
        this.result.set(result);
        const badges = rewardText({ xp_awarded: 0, new_badges: result.new_badges });
        if (badges) this.snackBar.open(badges, undefined, { duration: 5000 });
      },
      error: (error) => {
        this.submitting.set(false);
        this.submitError.set(apiErrorMessage(error, "Couldn't submit the quiz. Your answers are still here."));
      },
    });
  }
}
