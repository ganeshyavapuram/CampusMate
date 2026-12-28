import { Component, OnInit, computed, inject, signal, viewChild } from '@angular/core';
import { FormControl, FormGroup, FormGroupDirective, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { ClassSlot, WEEKDAYS } from '../../../shared/models/timetable.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { TimetableService } from '../services/timetable.service';

/** The weekly class timetable (US-007). */
@Component({
  selector: 'app-timetable-page',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    MatButtonModule,
    MatButtonToggleModule,
    MatCardModule,
    MatFormFieldModule,
    MatIconModule,
    MatInputModule,
    MatSelectModule,
    LoadStateComponent,
    EmptyStateComponent,
  ],
  templateUrl: './timetable.page.html',
  styleUrl: './timetable.page.css',
})
export class TimetablePage implements OnInit {
  private readonly timetable = inject(TimetableService);
  private readonly subjectsService = inject(SubjectsService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);
  private readonly formDirective = viewChild(FormGroupDirective);

  protected readonly weekdays = WEEKDAYS;
  /** Monday is 0 here, while JavaScript counts from Sunday. */
  private readonly todayIndex = (new Date().getDay() + 6) % 7;

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly slots = signal<ClassSlot[]>([]);
  protected readonly week = computed(() =>
    WEEKDAYS.map((name, day) => ({ name, slots: this.slots().filter((slot) => slot.weekday === day) })),
  );
  /** The one day shown on narrow screens. */
  protected readonly shownDay = signal(this.todayIndex);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly editing = signal<ClassSlot | null>(null);
  protected readonly saving = signal(false);
  protected readonly formError = signal<string | null>(null);

  protected readonly form = new FormGroup({
    subject_id: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    weekday: new FormControl(this.todayIndex, { nonNullable: true }),
    start_time: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    end_time: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    forkJoin({ subjects: this.subjectsService.list(), slots: this.timetable.list() }).subscribe({
      next: ({ subjects, slots }) => {
        this.subjects.set(subjects);
        this.slots.set(slots);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your timetable. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected save(): void {
    this.formError.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const slot = this.form.getRawValue();
    const editing = this.editing();
    this.saving.set(true);
    (editing ? this.timetable.update(editing.id, slot) : this.timetable.create(slot)).subscribe({
      next: (saved) => {
        this.saving.set(false);
        this.shownDay.set(saved.weekday);
        this.snackBar.open(editing ? 'Changes saved.' : `${saved.subject_name} class added.`, undefined, {
          duration: 3000,
        });
        this.resetForm();
        this.load();
      },
      error: (error) => {
        this.saving.set(false);
        this.formError.set(apiErrorMessage(error, "Couldn't save the class. Please try again."));
      },
    });
  }

  protected edit(slot: ClassSlot): void {
    this.editing.set(slot);
    this.formError.set(null);
    const { subject_id, weekday, start_time, end_time } = slot;
    this.form.reset({ subject_id, weekday, start_time, end_time });
  }

  /** Keeps the day, because classes are often entered one day at a time. */
  protected resetForm(): void {
    this.editing.set(null);
    this.formError.set(null);
    this.formDirective()?.resetForm({ weekday: this.form.controls.weekday.value });
  }

  protected confirmDelete(slot: ClassSlot): void {
    const data: ConfirmDialogData = {
      title: `Delete this ${slot.subject_name} class?`,
      message: [
        `${WEEKDAYS[slot.weekday]}, ${slot.start_time} – ${slot.end_time}.`,
        "It is removed from every week. Attendance you've logged stays.",
      ],
      confirmLabel: 'Delete class',
    };
    this.dialog
      .open(ConfirmDialogComponent, { data, width: '440px' })
      .afterClosed()
      .subscribe((confirmed) => {
        if (confirmed === true) this.delete(slot);
      });
  }

  private delete(slot: ClassSlot): void {
    this.timetable.delete(slot.id).subscribe({
      next: () => {
        if (this.editing()?.id === slot.id) this.resetForm();
        this.snackBar.open('Class deleted.', undefined, { duration: 3000 });
        this.load();
      },
      error: (error) => {
        this.snackBar.open(apiErrorMessage(error, "Couldn't delete the class. Please try again."), 'OK', {
          duration: 6000,
        });
        this.load();
      },
    });
  }
}
