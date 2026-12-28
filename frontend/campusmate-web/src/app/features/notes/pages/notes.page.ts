import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Router, RouterLink } from '@angular/router';
import { EMPTY, Subject as Stream, catchError, debounceTime, forkJoin, merge, switchMap } from 'rxjs';

import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { Upload, UploadFormComponent } from '../components/upload-form.component';
import { Note } from '../models/note.model';
import { NoteActionsService } from '../services/note-actions.service';
import { NotesService } from '../services/notes.service';

@Component({
  selector: 'app-notes-page',
  imports: [
    DatePipe,
    ReactiveFormsModule,
    RouterLink,
    MatButtonModule,
    MatCardModule,
    MatFormFieldModule,
    MatIconModule,
    MatInputModule,
    MatSelectModule,
    LoadStateComponent,
    UploadFormComponent,
    EmptyStateComponent,
  ],
  templateUrl: './notes.page.html',
})
export class NotesPage implements OnInit {
  private readonly notesService = inject(NotesService);
  private readonly subjectsService = inject(SubjectsService);
  private readonly actions = inject(NoteActionsService);
  private readonly router = inject(Router);
  private readonly snackBar = inject(MatSnackBar);
  private readonly changed = new Stream<void>();

  protected readonly search = new FormControl('', { nonNullable: true });
  protected readonly subjectFilter = new FormControl('', { nonNullable: true });
  /** Whether the list on screen is only a part of the student's notes. */
  protected readonly filtered = signal(false);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly notes = signal<Note[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly uploading = signal(false);
  protected readonly uploadError = signal<string | null>(null);

  constructor() {
    // switchMap drops the reply to an older search, so a slow one can't replace a newer one.
    merge(this.search.valueChanges.pipe(debounceTime(300)), this.subjectFilter.valueChanges, this.changed)
      .pipe(
        switchMap(() =>
          this.notesService.list(this.subjectFilter.value, this.search.value.trim()).pipe(
            catchError((error) => {
              this.snackBar.open(apiErrorMessage(error, "Couldn't load your notes. Please try again."), 'OK', {
                duration: 6000,
              });
              return EMPTY;
            }),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((notes) => {
        this.notes.set(notes);
        this.filtered.set(this.subjectFilter.value !== '' || this.search.value.trim() !== '');
      });
  }

  ngOnInit(): void {
    this.load();
  }

  protected rename(note: Note): void {
    this.actions.rename(note).subscribe(() => this.changed.next());
  }

  protected delete(note: Note): void {
    this.actions.delete(note).subscribe(() => this.changed.next());
  }

  protected load(): void {
    this.loadError.set(null);
    forkJoin({ subjects: this.subjectsService.list(), notes: this.notesService.list() }).subscribe({
      next: ({ subjects, notes }) => {
        this.subjects.set(subjects);
        this.notes.set(notes);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your notes. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected upload({ subjectId, file }: Upload): void {
    this.uploading.set(true);
    this.uploadError.set(null);
    this.notesService.upload(subjectId, file).subscribe({
      next: (note) => {
        this.uploading.set(false);
        void this.router.navigate(['/notes', note.id], { queryParams: { summarizeNow: 1 } });
      },
      error: (error) => {
        this.uploading.set(false);
        this.uploadError.set(apiErrorMessage(error, "Couldn't upload the note. Please try again."));
      },
    });
  }
}
