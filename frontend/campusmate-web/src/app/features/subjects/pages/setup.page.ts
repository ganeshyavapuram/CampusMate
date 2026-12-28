import { Component, ElementRef, afterNextRender, inject, signal, viewChild } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormArray, FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { ErrorStateMatcher, ShowOnDirtyErrorStateMatcher } from '@angular/material/core';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { Router } from '@angular/router';
import { firstValueFrom, map } from 'rxjs';

import { UserService } from '../../../core/user/user.service';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { localToday } from '../../../shared/utils/dates';
import { play } from '../../../shared/utils/motion';
import { notInPast, requiredText, studyHours } from '../../../shared/utils/validators';

const NAME_MAX = 100;

function subjectRow() {
  return new FormGroup({
    name: new FormControl('', { nonNullable: true, validators: [requiredText(NAME_MAX)] }),
    exam_date: new FormControl('', { nonNullable: true, validators: [notInPast(() => null)] }),
    is_weak_subject: new FormControl(false, { nonNullable: true }),
  });
}

/** A new student's first screen: subjects and daily study hours (US-004). */
@Component({
  selector: 'app-setup-page',
  imports: [
    ReactiveFormsModule,
    MatButtonModule,
    MatCardModule,
    MatCheckboxModule,
    MatFormFieldModule,
    MatIconModule,
    MatInputModule,
  ],
  providers: [{ provide: ErrorStateMatcher, useClass: ShowOnDirtyErrorStateMatcher }],
  templateUrl: './setup.page.html',
  styles: `
    fieldset {
      margin: 0 0 1rem;
      padding: 0 0 0.75rem;
      border: 0;
      border-bottom: 1px solid var(--mat-sys-outline-variant);
    }

    .row-end {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
  `,
})
export class SetupPage {
  private readonly subjectsService = inject(SubjectsService);
  private readonly userService = inject(UserService);
  private readonly router = inject(Router);

  protected readonly nameMax = NAME_MAX;
  protected readonly today = localToday();
  protected readonly rows = new FormArray([subjectRow()]);
  protected readonly form = new FormGroup({
    subjects: this.rows,
    hours: new FormControl<number | null>(2, { validators: [studyHours] }),
  });
  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly hasName = toSignal(
    this.form.valueChanges.pipe(map(() => this.rows.getRawValue().some((row) => row.name.trim() !== ''))),
    { initialValue: false },
  );

  private readonly page = viewChild.required<ElementRef<HTMLElement>>('page');

  constructor() {
    // The first thing a new student sees: the two questions arrive one after the other.
    afterNextRender(() => {
      [...this.page().nativeElement.querySelectorAll('h1, .page-intro, mat-card')].forEach((part, i) => {
        void play(
          part,
          { opacity: [0, 1], transform: ['translateY(24px)', 'none'] },
          { duration: 0.3, delay: i * 0.08 },
        );
      });
    });
  }

  protected addRow(): void {
    this.rows.push(subjectRow());
  }

  protected async finish(): Promise<void> {
    this.error.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.rows.controls.forEach((row) => row.controls.name.markAsDirty());
      return;
    }
    this.saving.set(true);
    let saving = 'your subjects';
    try {
      for (const row of this.rows.controls) {
        if (row.disabled) continue; // saved by an earlier try
        const { name, exam_date, is_weak_subject } = row.getRawValue();
        saving = `"${name.trim()}"`;
        await firstValueFrom(
          this.subjectsService.create({ name: name.trim(), exam_date: exam_date || null, is_weak_subject }),
        );
        row.disable();
      }
      saving = 'your study hours';
      await firstValueFrom(
        this.userService.update({
          daily_study_hours: this.form.controls.hours.value!,
          time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        }),
      );
      await this.router.navigate(['/dashboard']);
    } catch (error) {
      this.error.set(apiErrorMessage(error, `Couldn't save ${saving}. Please try again.`));
    } finally {
      this.saving.set(false);
    }
  }
}
