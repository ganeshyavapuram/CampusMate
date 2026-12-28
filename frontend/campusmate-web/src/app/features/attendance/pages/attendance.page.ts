import { Component, OnInit, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';

import { AttendanceStatusComponent } from '../../../shared/components/attendance-status/attendance-status.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { AttendanceSummary } from '../../../shared/models/attendance.model';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { localToday } from '../../../shared/utils/dates';
import { AttendanceService } from '../services/attendance.service';

@Component({
  selector: 'app-attendance-page',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    MatButtonModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    AttendanceStatusComponent,
    LoadStateComponent,
  ],
  templateUrl: './attendance.page.html',
  styles: `
    .subject-cards {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr));
      gap: 1rem;
    }

    h3 {
      margin: 0;
      font-size: 1rem;
      font-weight: 600;
      overflow-wrap: anywhere;
    }
  `,
})
export class AttendancePage implements OnInit {
  private readonly attendance = inject(AttendanceService);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly today = localToday();
  protected readonly summaries = signal<AttendanceSummary[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly saving = signal(false);
  protected readonly formError = signal<string | null>(null);

  protected readonly form = new FormGroup({
    subject_id: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    date: new FormControl(this.today, {
      nonNullable: true,
      validators: [Validators.required, ({ value }) => (value > localToday() ? { future: true } : null)],
    }),
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    this.attendance.summary().subscribe({
      next: (summaries) => {
        this.summaries.set(summaries);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your attendance. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected log(present: boolean): void {
    this.formError.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.attendance.record({ ...this.form.getRawValue(), present }).subscribe({
      next: ({ summary }) => {
        this.saving.set(false);
        this.show(summary);
        this.snackBar.open(`${summary.subject_name}: ${present ? 'present' : 'absent'} logged.`, undefined, {
          duration: 3000,
        });
      },
      error: (error) => {
        this.saving.set(false);
        this.formError.set(apiErrorMessage(error, "Couldn't log the class. Please try again."));
      },
    });
  }

  /** Replaces one subject's figures with the ones the back end just worked out. */
  protected show(changed: AttendanceSummary): void {
    this.summaries.update((all) => all.map((s) => (s.subject_id === changed.subject_id ? changed : s)));
  }
}
