import { Injectable, inject } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { EMPTY, Observable, catchError, filter, switchMap, tap } from 'rxjs';

import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { RenameNoteDialog } from '../components/rename-note.dialog';
import { Note, NoteDetail } from '../models/note.model';
import { NotesService } from './notes.service';

/** Renaming and deleting a note, from the list and from the note's own page (US-021). */
@Injectable({ providedIn: 'root' })
export class NoteActionsService {
  private readonly notesService = inject(NotesService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);

  /** Emits the renamed note, or nothing if the student cancels. */
  rename(note: Note): Observable<NoteDetail> {
    return this.dialog
      .open<RenameNoteDialog, Note, NoteDetail>(RenameNoteDialog, { data: note, width: '480px' })
      .afterClosed()
      .pipe(filter((renamed): renamed is NoteDetail => !!renamed));
  }

  /** Emits once the note is gone, or nothing if the student cancels or it fails. */
  delete(note: Note): Observable<void> {
    const data: ConfirmDialogData = {
      title: `Delete "${note.title}"?`,
      message: ["Its summary, quiz, quiz scores and file are deleted too. This can't be undone."],
      confirmLabel: 'Delete note',
    };
    return this.dialog
      .open(ConfirmDialogComponent, { data, width: '440px' })
      .afterClosed()
      .pipe(
        filter((confirmed) => confirmed === true),
        switchMap(() => this.notesService.delete(note.id)),
        tap(() => this.snackBar.open(`"${note.title}" deleted.`, undefined, { duration: 3000 })),
        catchError((error) => {
          this.snackBar.open(apiErrorMessage(error, "Couldn't delete the note. Please try again."), 'OK', {
            duration: 6000,
          });
          return EMPTY;
        }),
      );
  }
}
