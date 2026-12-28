import { Component, OnInit, input, output, viewChild } from '@angular/core';
import { FormControl, FormGroup, FormGroupDirective, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { ErrorStateMatcher, ShowOnDirtyErrorStateMatcher } from '@angular/material/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';

import { Subject } from '../../../shared/models/subject.model';
import { localToday } from '../../../shared/utils/dates';
import { notInPast, requiredText } from '../../../shared/utils/validators';
import { Assignment, AssignmentInput } from '../../../shared/models/assignment.model';

const TITLE_MAX = 150;
const DESCRIPTION_MAX = 500;

/** The fields of an assignment. It only checks them: the page that shows it sends the request. */
@Component({
  selector: 'app-assignment-form',
  imports: [ReactiveFormsModule, MatButtonModule, MatFormFieldModule, MatInputModule, MatSelectModule],
  providers: [{ provide: ErrorStateMatcher, useClass: ShowOnDirtyErrorStateMatcher }],
  template: `
    <form [formGroup]="form" (ngSubmit)="submit()" novalidate data-testid="assignment-form">
      <div class="form-fields">
        <mat-form-field appearance="outline" class="wide">
          <mat-label>Title</mat-label>
          <input matInput formControlName="title" autocomplete="off" data-testid="title-input" />
          @if (form.controls.title.hasError('required')) {
            <mat-error>Enter a title.</mat-error>
          } @else if (form.controls.title.hasError('tooLong')) {
            <mat-error>Use {{ titleMax }} characters or fewer.</mat-error>
          }
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Subject</mat-label>
          <mat-select formControlName="subject_id" data-testid="subject-select">
            @for (subject of subjects(); track subject.id) {
              <mat-option [value]="subject.id">{{ subject.name }}</mat-option>
            }
          </mat-select>
          <mat-error>Choose a subject.</mat-error>
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Due date</mat-label>
          <input matInput type="date" formControlName="due_date" [min]="today" data-testid="due-date-input" />
          @if (form.controls.due_date.hasError('required')) {
            <mat-error>Choose a due date.</mat-error>
          } @else {
            <mat-error>The due date can't be in the past.</mat-error>
          }
        </mat-form-field>
        <mat-form-field appearance="outline" class="full">
          <mat-label>Description</mat-label>
          <textarea matInput rows="2" formControlName="description" data-testid="description-input"></textarea>
          <mat-hint>Optional</mat-hint>
          <mat-error>Use {{ descriptionMax }} characters or fewer.</mat-error>
        </mat-form-field>
      </div>
      <div class="form-actions">
        <ng-content />
        <button mat-flat-button type="submit" [disabled]="saving()" data-testid="save-assignment">
          {{ submitLabel() }}
        </button>
      </div>
    </form>
  `,
})
export class AssignmentFormComponent implements OnInit {
  readonly subjects = input.required<Subject[]>();
  /** The assignment being edited; leave out to add one. */
  readonly value = input<Assignment | null>(null);
  readonly saving = input(false);
  readonly submitLabel = input.required<string>();
  readonly saved = output<AssignmentInput>();

  protected readonly titleMax = TITLE_MAX;
  protected readonly descriptionMax = DESCRIPTION_MAX;
  protected readonly today = localToday();
  protected readonly form = new FormGroup({
    title: new FormControl('', { nonNullable: true, validators: [requiredText(TITLE_MAX)] }),
    subject_id: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    due_date: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, notInPast(() => this.value()?.due_date)],
    }),
    description: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(DESCRIPTION_MAX)] }),
  });
  private readonly directive = viewChild.required(FormGroupDirective);

  ngOnInit(): void {
    const value = this.value();
    if (value) {
      const { title, subject_id, due_date, description } = value;
      this.form.reset({ title, subject_id, due_date, description: description ?? '' });
    }
  }

  reset(): void {
    this.directive().resetForm();
  }

  protected submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return; // nothing is sent until the form is valid
    }
    const { title, description, ...rest } = this.form.getRawValue();
    this.saved.emit({ ...rest, title: title.trim(), description: description.trim() || null });
  }
}
