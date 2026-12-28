import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal, viewChild } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { Upload, UploadFormComponent } from '../components/upload-form.component';
import { Note } from '../models/note.model';
import { NotesService } from '../services/notes.service';

@Component({
  selector: 'app-notes-page',
  imports: [DatePipe, RouterLink, MatCardModule, LoadStateComponent, UploadFormComponent],
  templateUrl: './notes.page.html',
})
export class NotesPage implements OnInit {
  private readonly notesService = inject(NotesService);
  private readonly subjectsService = inject(SubjectsService);
  private readonly snackBar = inject(MatSnackBar);
  private readonly uploadForm = viewChild(UploadFormComponent);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly notes = signal<Note[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly uploading = signal(false);
  protected readonly uploadError = signal<string | null>(null);

  ngOnInit(): void {
    this.load();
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
        this.uploadForm()?.clearFile();
        this.snackBar.open(`"${note.title}" uploaded.`, undefined, { duration: 3000 });
        this.load();
      },
      error: (error) => {
        this.uploading.set(false);
        this.uploadError.set(apiErrorMessage(error, "Couldn't upload the note. Please try again."));
      },
    });
  }
}
