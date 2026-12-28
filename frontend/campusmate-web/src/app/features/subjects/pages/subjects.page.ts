import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal, viewChild } from '@angular/core';
import { FormControl, FormGroup, FormGroupDirective, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { ErrorStateMatcher, ShowOnDirtyErrorStateMatcher } from '@angular/material/core';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Observable } from 'rxjs';

import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { localToday } from '../../../shared/utils/dates';
import { notInPast, requiredText } from '../../../shared/utils/validators';
import { Subject, SubjectDeletePreview, SubjectInput } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';

export const NAME_MAX_LENGTH = 100;

/** "Also removes 2 assignments, 1 note and 3 attendance records." for the delete dialog. */
export function describeRemovals(preview: SubjectDeletePreview): string {
  const parts = [
    [preview.assignments, 'assignment', 'assignments'],
    [preview.notes, 'note', 'notes'],
    [preview.study_sessions, 'study session', 'study sessions'],
    [preview.attendance_records, 'attendance record', 'attendance records'],
  ] as const;
  const counted = parts.filter(([n]) => n > 0).map(([n, one, many]) => `${n} ${n === 1 ? one : many}`);
  if (counted.length === 0) {
    return 'It has no assignments, notes, study sessions or attendance records.';
  }
  const list = counted.length === 1 ? counted[0] : `${counted.slice(0, -1).join(', ')} and ${counted.at(-1)}`;
  return `This will also permanently remove ${list}.`;
}

@Component({
  selector: 'app-subjects-page',
  imports: [
    DatePipe,
    ReactiveFormsModule,
    MatButtonModule,
    MatCardModule,
    MatCheckboxModule,
    MatFormFieldModule,
    MatIconModule,
    MatInputModule,
    MatProgressSpinnerModule,
    EmptyStateComponent,
  ],
  // Errors show after typing or submitting, not just for clicking away from the empty name field.
  providers: [{ provide: ErrorStateMatcher, useClass: ShowOnDirtyErrorStateMatcher }],
  templateUrl: './subjects.page.html',
  styleUrl: './subjects.page.css',
})
export class SubjectsPage implements OnInit {
  private readonly subjectsService = inject(SubjectsService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly nameMaxLength = NAME_MAX_LENGTH;
  protected readonly today = localToday();

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly editing = signal<Subject | null>(null);
  protected readonly saving = signal(false);
  protected readonly formError = signal<string | null>(null);
  protected readonly busyId = signal<string | null>(null);

  protected readonly form = new FormGroup({
    name: new FormControl('', { nonNullable: true, validators: [requiredText(NAME_MAX_LENGTH)] }),
    examDate: new FormControl('', { nonNullable: true, validators: [notInPast(() => this.editing()?.exam_date)] }),
    isWeak: new FormControl(false, { nonNullable: true }),
  });

  private readonly formDirective = viewChild.required(FormGroupDirective);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.loadError.set(null);
    this.subjectsService.list().subscribe({
      next: (subjects) => {
        this.subjects.set(subjects);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your subjects. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected save(): void {
    this.formError.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return; // nothing is sent until the form is valid
    }

    const { name, examDate, isWeak } = this.form.getRawValue();
    const input: SubjectInput = { name: name.trim(), is_weak_subject: isWeak, exam_date: examDate || null };
    const editing = this.editing();
    const request: Observable<Subject> = editing
      ? this.subjectsService.update(editing.id, input)
      : this.subjectsService.create(input);

    this.saving.set(true);
    request.subscribe({
      next: (saved) => {
        this.saving.set(false);
        this.snackBar.open(editing ? 'Changes saved.' : `"${saved.name}" added.`, undefined, { duration: 3000 });
        this.resetForm();
        this.load();
      },
      error: (error) => {
        this.saving.set(false);
        this.formError.set(apiErrorMessage(error, "Couldn't save the subject. Please try again."));
      },
    });
  }

  protected startEdit(subject: Subject): void {
    this.editing.set(subject);
    this.formError.set(null);
    this.form.reset({ name: subject.name, examDate: subject.exam_date ?? '', isWeak: subject.is_weak_subject });
    // An exam date that has already passed may stay as it is; only a newly picked date must be today or later.
    this.form.controls.examDate.updateValueAndValidity();
  }

  protected cancelEdit(): void {
    this.resetForm();
  }

  protected confirmDelete(subject: Subject): void {
    this.busyId.set(subject.id);
    this.subjectsService.deletePreview(subject.id).subscribe({
      next: (preview) => {
        this.busyId.set(null);
        const data: ConfirmDialogData = {
          title: `Delete "${subject.name}"?`,
          message: [describeRemovals(preview), "This can't be undone."],
          confirmLabel: 'Delete subject',
        };
        this.dialog
          .open(ConfirmDialogComponent, { data, width: '440px' })
          .afterClosed()
          .subscribe((confirmed) => {
            if (confirmed === true) this.delete(subject);
          });
      },
      error: (error) => {
        this.busyId.set(null);
        this.snackBar.open(apiErrorMessage(error, "Couldn't check what would be deleted. Please try again."), 'OK', {
          duration: 5000,
        });
        if (error?.status === 404) this.load();
      },
    });
  }

  private delete(subject: Subject): void {
    this.busyId.set(subject.id);
    this.subjectsService.delete(subject.id).subscribe({
      next: () => {
        this.busyId.set(null);
        if (this.editing()?.id === subject.id) this.resetForm();
        this.snackBar.open(`"${subject.name}" deleted.`, undefined, { duration: 3000 });
        this.load();
      },
      error: (error) => {
        this.busyId.set(null);
        this.snackBar.open(apiErrorMessage(error, "Couldn't delete the subject. Please try again."), 'OK', {
          duration: 5000,
        });
        this.load();
      },
    });
  }

  private resetForm(): void {
    this.editing.set(null);
    this.formError.set(null);
    // resetForm also clears the "submitted" flag; form.reset() alone would show the empty name as an error.
    this.formDirective().resetForm({ name: '', examDate: '', isWeak: false });
  }
}
