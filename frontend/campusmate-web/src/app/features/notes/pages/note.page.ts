import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { RouterLink } from '@angular/router';

import { AiProgressComponent } from '../../../shared/components/ai-progress/ai-progress.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { NoteDetail } from '../models/note.model';
import { NotesService } from '../services/notes.service';

/** One note with its AI summary (US-017). */
@Component({
  selector: 'app-note-page',
  imports: [DatePipe, RouterLink, MatButtonModule, MatCardModule, AiProgressComponent, LoadStateComponent],
  templateUrl: './note.page.html',
  styleUrl: './note.page.css',
})
export class NotePage implements OnInit {
  private readonly notesService = inject(NotesService);

  /** From the address, /notes/:id. */
  readonly id = input.required<string>();
  /** "1" right after an upload: the summary is then made without another click. */
  readonly summarizeNow = input<string>();

  protected readonly note = signal<NoteDetail | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly summarizing = signal(false);
  protected readonly summaryError = signal<string | null>(null);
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
    this.summarizing.set(true);
    this.summaryError.set(null);
    this.notesService.summarize(this.id()).subscribe({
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
