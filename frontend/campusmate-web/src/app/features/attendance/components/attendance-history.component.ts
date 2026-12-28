import { DatePipe } from '@angular/common';
import { Component, effect, inject, input, output, signal, untracked } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatSnackBar } from '@angular/material/snack-bar';

import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { AttendanceSummary } from '../../../shared/models/attendance.model';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { AttendanceRecord } from '../models/attendance.model';
import { AttendanceService } from '../services/attendance.service';

/** One subject's logged classes, newest first, with a switch and a delete button on each (US-031). */
@Component({
  selector: 'app-attendance-history',
  imports: [DatePipe, MatButtonModule, MatIconModule, MatSlideToggleModule, LoadStateComponent],
  template: `
    <app-load-state [loading]="loading()" [error]="loadError()" label="Loading history" (retry)="load()">
      <ul>
        @for (record of records(); track record.id) {
          <li data-testid="record">
            <span class="date">{{ record.date | date: 'EEE d MMM y' }}</span>
            <mat-slide-toggle
              [checked]="record.present"
              [disabled]="busy()"
              [aria-label]="'Present on ' + (record.date | date: 'd MMMM y')"
              (change)="setPresent(record, $event.checked)"
              data-testid="present-switch"
            >
              {{ record.present ? 'Present' : 'Absent' }}
            </mat-slide-toggle>
            <button
              mat-icon-button
              type="button"
              [disabled]="busy()"
              [attr.aria-label]="'Delete ' + (record.date | date: 'd MMMM y')"
              (click)="confirmDelete(record)"
              data-testid="delete-record"
            >
              <mat-icon>delete</mat-icon>
            </button>
          </li>
        } @empty {
          <li class="muted">No classes logged yet</li>
        }
      </ul>
    </app-load-state>
  `,
  styles: `
    ul {
      list-style: none;
      margin: 0.5rem 0 0;
      padding: 0;
      max-height: 20rem;
      overflow-y: auto;
    }

    li {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      min-height: 48px;
      border-top: 1px solid var(--mat-sys-outline-variant, #c4c6d0);
    }

    .date {
      flex: 1;
    }
  `,
})
export class AttendanceHistoryComponent {
  private readonly attendance = inject(AttendanceService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);

  /** The subject's current figures. New figures mean a record changed, so the list is loaded again. */
  readonly summary = input.required<AttendanceSummary>();
  readonly changed = output<AttendanceSummary>();

  protected readonly records = signal<AttendanceRecord[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly busy = signal(false);

  constructor() {
    effect(() => {
      this.summary();
      untracked(() => this.load());
    });
  }

  protected load(): void {
    this.loadError.set(null);
    this.attendance.records(this.summary().subject_id).subscribe({
      next: (records) => {
        this.records.set(records);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load the history. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected setPresent(record: AttendanceRecord, present: boolean): void {
    this.busy.set(true);
    this.attendance.update(record.id, present).subscribe({
      next: ({ summary }) => {
        this.busy.set(false);
        this.changed.emit(summary);
      },
      error: (error) => this.fail(error, "Couldn't change it. Please try again."),
    });
  }

  protected confirmDelete(record: AttendanceRecord): void {
    const day = new DatePipe('en-US').transform(record.date, 'd MMM y');
    const data: ConfirmDialogData = {
      title: `Delete the entry for ${day}?`,
      message: ["Your percentage will be worked out again. This can't be undone."],
      confirmLabel: 'Delete entry',
    };
    this.dialog
      .open(ConfirmDialogComponent, { data, width: '440px' })
      .afterClosed()
      .subscribe((confirmed) => {
        if (confirmed === true) this.delete(record);
      });
  }

  private delete(record: AttendanceRecord): void {
    this.busy.set(true);
    this.attendance.delete(record.id).subscribe({
      next: (summary) => {
        this.busy.set(false);
        this.changed.emit(summary);
      },
      error: (error) => this.fail(error, "Couldn't delete it. Please try again."),
    });
  }

  private fail(error: unknown, fallback: string): void {
    this.busy.set(false);
    this.snackBar.open(apiErrorMessage(error, fallback), 'OK', { duration: 6000 });
    this.records.set([]); // drawn again below, so the switch goes back to what is really saved
    this.load();
  }
}
