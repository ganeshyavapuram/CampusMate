import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Router, RouterLink } from '@angular/router';
import { Observable } from 'rxjs';

import { AiProgressComponent } from '../../../shared/components/ai-progress/ai-progress.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { QuizScoresComponent } from '../components/quiz-scores.component';
import { NoteDetail } from '../models/note.model';
import { NoteActionsService } from '../services/note-actions.service';
import { NotesService } from '../services/notes.service';

/** One note with its AI summary (US-017). */
@Component({
  selector: 'app-note-page',
  imports: [
    DatePipe,
    RouterLink,
    MatButtonModule,
    MatCardModule,
    MatIconModule,
    AiProgressComponent,
    LoadStateComponent,
    QuizScoresComponent,
  ],
  templateUrl: './note.page.html',
  styleUrl: './note.page.css',
})
export class NotePage implements OnInit {
  private readonly notesService = inject(NotesService);
  private readonly actions = inject(NoteActionsService);
  private readonly router = inject(Router);
  private readonly snackBar = inject(MatSnackBar);

  /** From the address, /notes/:id. */
  readonly id = input.required<string>();
  /** "1" right after an upload: the summary is then made without another click. */
  readonly summarizeNow = input<string>();

  protected readonly note = signal<NoteDetail | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly summarizing = signal(false);
  protected readonly summaryError = signal<string | null>(null);
  /** What Retry repeats after a failure. */
  protected retrySummary = (): void => this.summarize();
  protected readonly makingQuiz = signal(false);
  protected readonly quizError = signal<string | null>(null);
  /** The AI writes one point per line, starting with "- ". */
  protected readonly points = computed(() =>
    (this.note()?.summary ?? '')
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => line)
      .map((line) => ({ bullet: /^[-*•] /.test(line), text: line.replace(/^[-*•] /, '') })),
  );

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    this.notesService.get(this.id()).subscribe({
      next: (note) => {
        this.note.set(note);
        if (!note.summary && this.summarizeNow() === '1') this.summarize();
      },
      error: (error) => this.loadError.set(apiErrorMessage(error, "Couldn't load the note. Please try again.")),
    });
  }

  protected summarize(): void {
    this.retrySummary = () => this.summarize();
    this.runSummary(this.notesService.summarize(this.id()));
  }

  protected regenerateSummary(): void {
    this.retrySummary = () => this.regenerateSummary();
    this.runSummary(this.notesService.regenerateSummary(this.id()));
  }

  protected regenerateQuiz(): void {
    this.makingQuiz.set(true);
    this.quizError.set(null);
    this.notesService.regenerateQuiz(this.id()).subscribe({
      next: () => {
        this.makingQuiz.set(false);
        this.snackBar.open('Your new quiz is ready.', undefined, { duration: 3000 });
      },
      error: (error) => {
        this.makingQuiz.set(false);
        this.quizError.set(apiErrorMessage(error, "Couldn't write a new quiz. Please try again."));
      },
    });
  }

  protected rename(note: NoteDetail): void {
    this.actions.rename(note).subscribe((renamed) => this.note.set(renamed));
  }

  protected delete(note: NoteDetail): void {
    this.actions.delete(note).subscribe(() => void this.router.navigate(['/notes']));
  }

  private runSummary(request: Observable<NoteDetail>): void {
    this.summarizing.set(true);
    this.summaryError.set(null);
    request.subscribe({
      next: (note) => {
        this.summarizing.set(false);
        this.note.set(note);
      },
      error: (error) => {
        this.summarizing.set(false);
        this.summaryError.set(apiErrorMessage(error, "Couldn't write the summary. Please try again."));
      },
    });
  }
}
