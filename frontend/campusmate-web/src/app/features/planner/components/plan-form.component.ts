import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, input, output, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

import { Subject } from '../../../shared/models/subject.model';
import { localToday } from '../../../shared/utils/dates';
import { studyHours } from '../../../shared/utils/validators';

export interface PlanRequest {
  subject_ids: string[];
  daily_hours: number;
}

/** What the AI needs to know for a timetable: which subjects and how many hours a day (US-010, US-011). */
@Component({
  selector: 'app-plan-form',
  imports: [
    DatePipe,
    ReactiveFormsModule,
    MatButtonModule,
    MatCheckboxModule,
    MatFormFieldModule,
    MatInputModule,
  ],
  template: `
    <form [formGroup]="form" (ngSubmit)="submit()" novalidate data-testid="plan-form">
      <fieldset>
        <legend class="section-title">Subjects to plan for</legend>
        @for (choice of choices(); track choice.subject.id) {
          <div class="choice">
            <mat-checkbox
              [checked]="chosen().has(choice.subject.id)"
              [disabled]="choice.examPassed"
              (change)="toggle(choice.subject.id, $event.checked)"
              data-testid="subject"
            >
              {{ choice.subject.name }}
            </mat-checkbox>
            @if (choice.subject.is_weak_subject) {
              <span class="chip chip-warn">Weak</span>
            }
            <span class="muted">
              @if (choice.examPassed) {
                Exam was on {{ choice.subject.exam_date | date: 'd MMM y' }}
              } @else if (choice.subject.exam_date) {
                Exam {{ choice.subject.exam_date | date: 'd MMM y' }}
              } @else {
                No exam date
              }
            </span>
          </div>
        }
      </fieldset>
      @if (submitted() && chosen().size === 0) {
        <p class="form-error" role="alert" data-testid="no-choice">Choose at least one subject.</p>
      }
      <mat-form-field appearance="outline" class="hours">
        <mat-label>Study hours a day</mat-label>
        <input matInput type="number" min="0.5" max="12" step="0.5" formControlName="hours" data-testid="hours-input" />
        <mat-error>Choose 0.5 to 12 hours, in half hours.</mat-error>
      </mat-form-field>
      <div class="form-actions">
        <button mat-flat-button type="submit" [disabled]="busy()" data-testid="submit-plan">{{ submitLabel() }}</button>
      </div>
    </form>
  `,
  styles: `
    fieldset {
      margin: 0 0 1rem;
      padding: 0;
      border: 0;
    }

    .choice {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0 0.5rem;
    }

    .hours {
      width: 200px;
    }
  `,
})
export class PlanFormComponent implements OnInit {
  readonly subjects = input.required<Subject[]>();
  readonly savedHours = input.required<number | null>();
  readonly busy = input(false);
  readonly submitLabel = input.required<string>();
  readonly requested = output<PlanRequest>();

  protected readonly choices = computed(() =>
    this.subjects().map((subject) => ({
      subject,
      examPassed: subject.exam_date !== null && subject.exam_date < localToday(),
    })),
  );
  protected readonly chosen = signal<ReadonlySet<string>>(new Set());
  protected readonly submitted = signal(false);
  protected readonly form = new FormGroup({
    hours: new FormControl<number | null>(null, { validators: [studyHours] }),
  });

  ngOnInit(): void {
    this.form.setValue({ hours: this.savedHours() });
    this.chosen.set(new Set(this.choices().flatMap((c) => (c.examPassed ? [] : [c.subject.id]))));
  }

  protected toggle(id: string, checked: boolean): void {
    this.chosen.update((chosen) => {
      const next = new Set(chosen);
      if (checked) next.add(id);
      else next.delete(id);
      return next;
    });
  }

  protected submit(): void {
    this.submitted.set(true);
    this.form.markAllAsTouched();
    if (this.form.invalid || this.chosen().size === 0) return;
    this.requested.emit({ subject_ids: [...this.chosen()], daily_hours: this.form.controls.hours.value! });
  }
}
