import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

import { apiErrorMessage } from '../../../shared/utils/api-error';
import { requiredText } from '../../../shared/utils/validators';
import { Note, NoteDetail } from '../models/note.model';
import { NotesService } from '../services/notes.service';

const TITLE_MAX = 150;

/** Changes a note's title. Closes with the renamed note. */
@Component({
  selector: 'app-rename-note-dialog',
  imports: [ReactiveFormsModule, MatButtonModule, MatDialogModule, MatFormFieldModule, MatInputModule],
  template: `
    <h2 mat-dialog-title>Rename note</h2>
    <form [formGroup]="form" (ngSubmit)="save()" novalidate data-testid="rename-form">
      <mat-dialog-content>
        <mat-form-field appearance="outline" class="title">
          <mat-label>Title</mat-label>
          <input matInput formControlName="title" autocomplete="off" cdkFocusInitial data-testid="title-input" />
          @if (form.controls.title.hasError('required')) {
            <mat-error>Enter a title.</mat-error>
          } @else {
            <mat-error>Use {{ titleMax }} characters or fewer.</mat-error>
          }
        </mat-form-field>
        @if (error()) {
          <p class="form-error" role="alert" data-testid="rename-error">{{ error() }}</p>
        }
      </mat-dialog-content>
      <mat-dialog-actions align="end">
        <button mat-button type="button" mat-dialog-close>Cancel</button>
        <button mat-flat-button type="submit" [disabled]="saving()">Save</button>
      </mat-dialog-actions>
    </form>
  `,
  styles: `
    .title {
      width: 100%;
      padding-top: 0.5rem;
    }
  `,
})
export class RenameNoteDialog {
  private readonly note = inject<Note>(MAT_DIALOG_DATA);
  private readonly dialogRef = inject<MatDialogRef<RenameNoteDialog, NoteDetail>>(MatDialogRef);
  private readonly notesService = inject(NotesService);

  protected readonly titleMax = TITLE_MAX;
  protected readonly form = new FormGroup({
    title: new FormControl(this.note.title, { nonNullable: true, validators: [requiredText(TITLE_MAX)] }),
  });
  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);

  protected save(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    this.saving.set(true);
    this.notesService.rename(this.note.id, this.form.controls.title.value.trim()).subscribe({
      next: (renamed) => this.dialogRef.close(renamed),
      error: (error) => {
        this.saving.set(false);
        this.error.set(apiErrorMessage(error, "Couldn't rename the note. Please try again."));
      },
    });
  }
}
