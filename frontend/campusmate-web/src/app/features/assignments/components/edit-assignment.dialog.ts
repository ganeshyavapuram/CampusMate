import { Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';

import { Subject } from '../../../shared/models/subject.model';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { Assignment, AssignmentInput } from '../../../shared/models/assignment.model';
import { AssignmentsService } from '../services/assignments.service';
import { AssignmentFormComponent } from './assignment-form.component';

export interface EditAssignmentData {
  assignment: Assignment;
  subjects: Subject[];
}

/** Edits one assignment. Closes with true once it is saved; a failed save keeps it open with the message. */
@Component({
  selector: 'app-edit-assignment-dialog',
  imports: [MatDialogModule, MatButtonModule, AssignmentFormComponent],
  template: `
    <h2 mat-dialog-title>Edit assignment</h2>
    <mat-dialog-content>
      <app-assignment-form
        class="edit-form"
        [subjects]="data.subjects"
        [value]="data.assignment"
        [saving]="saving()"
        submitLabel="Save changes"
        (saved)="save($event)"
      >
        <button mat-button type="button" mat-dialog-close>Cancel</button>
      </app-assignment-form>
      @if (error()) {
        <p class="form-error" role="alert" data-testid="edit-error">{{ error() }}</p>
      }
    </mat-dialog-content>
  `,
  styles: `
    .edit-form {
      display: block;
      padding-top: 0.5rem;
    }
  `,
})
export class EditAssignmentDialog {
  protected readonly data = inject<EditAssignmentData>(MAT_DIALOG_DATA);
  private readonly dialogRef = inject<MatDialogRef<EditAssignmentDialog, boolean>>(MatDialogRef);
  private readonly assignmentsService = inject(AssignmentsService);

  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);

  protected save(input: AssignmentInput): void {
    this.saving.set(true);
    this.error.set(null);
    this.assignmentsService.update(this.data.assignment.id, input).subscribe({
      next: () => this.dialogRef.close(true),
      error: (error) => {
        this.saving.set(false);
        this.error.set(apiErrorMessage(error, "Couldn't save the changes. Please try again."));
      },
    });
  }
}
