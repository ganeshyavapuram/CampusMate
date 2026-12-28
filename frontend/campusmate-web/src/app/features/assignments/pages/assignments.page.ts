import { DatePipe } from '@angular/common';
import {
  Component,
  Injector,
  OnInit,
  afterNextRender,
  computed,
  effect,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar } from '@angular/material/snack-bar';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Observable } from 'rxjs';

import { RemindersService } from '../../../core/reminders/reminders.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { DeadlineChipComponent } from '../../../shared/components/deadline-chip/deadline-chip.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { rewardText } from '../../../shared/utils/rewards';
import { AssignmentFormComponent } from '../components/assignment-form.component';
import { EditAssignmentData, EditAssignmentDialog } from '../components/edit-assignment.dialog';
import { Assignment, AssignmentInput } from '../../../shared/models/assignment.model';
import { AssignmentsService } from '../services/assignments.service';

@Component({
  selector: 'app-assignments-page',
  imports: [
    DatePipe,
    RouterLink,
    MatButtonModule,
    MatButtonToggleModule,
    MatCardModule,
    MatIconModule,
    DeadlineChipComponent,
    LoadStateComponent,
    AssignmentFormComponent,
    EmptyStateComponent,
  ],
  templateUrl: './assignments.page.html',
  styles: `
    .list-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem 1rem;
      margin-bottom: 1rem;
    }

    .list-head .section-title {
      margin: 0;
    }

    .highlighted {
      background: var(--mat-sys-secondary-container);
    }
  `,
})
export class AssignmentsPage implements OnInit {
  private readonly assignmentsService = inject(AssignmentsService);

  private readonly subjectsService = inject(SubjectsService);
  private readonly snackBar = inject(MatSnackBar);
  private readonly reminders = inject(RemindersService);
  private readonly dialog = inject(MatDialog);
  private readonly form = viewChild(AssignmentFormComponent);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly subjectsLoaded = signal(false);
  protected readonly saving = signal(false);
  protected readonly assignments = signal<Assignment[]>([]);
  protected readonly busyId = signal<string | null>(null);
  protected readonly filter = signal<Assignment['status']>('pending');
  protected readonly shown = computed(() => this.assignments().filter((a) => a.status === this.filter()));
  /** The assignment a reminder link points to. */
  protected readonly linked = toSignal(inject(ActivatedRoute).fragment);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);

  constructor() {
    const injector = inject(Injector);
    effect(() => {
      const id = this.linked();
      if (!id || !this.assignments().some((a) => a.id === id)) return;
      afterNextRender(() => document.getElementById(id)?.scrollIntoView?.({ block: 'center' }), { injector });
    });
  }

  ngOnInit(): void {
    this.load();
    this.subjectsService.list().subscribe({
      next: (subjects) => {
        this.subjects.set(subjects);
        this.subjectsLoaded.set(true);
      },
      error: (error) => this.fail(error, "Couldn't load your subjects. Reload the page to add an assignment."),
    });
  }

  protected add(input: AssignmentInput): void {
    this.saving.set(true);
    this.assignmentsService.create(input).subscribe({
      next: (created) => {
        this.saving.set(false);
        this.form()?.reset();
        this.snackBar.open(`"${created.title}" added.`, undefined, { duration: 3000 });
        this.load();
      },
      error: (error) => {
        this.saving.set(false);
        this.fail(error, "Couldn't add the assignment. Please try again.");
      },
    });
  }

  protected complete(assignment: Assignment): void {
    this.change(assignment, this.assignmentsService.complete(assignment.id), "Couldn't mark it complete.", (done) =>
      `"${assignment.title}" completed. ${rewardText(done.reward)}`.trim(),
    );
  }

  protected reopen(assignment: Assignment): void {
    this.change(assignment, this.assignmentsService.reopen(assignment.id), "Couldn't reopen it.", () =>
      `"${assignment.title}" is pending again.`,
    );
  }

  protected edit(assignment: Assignment): void {
    const data: EditAssignmentData = { assignment, subjects: this.subjects() };
    this.dialog
      .open(EditAssignmentDialog, { data, width: '640px' })
      .afterClosed()
      .subscribe((saved) => {
        if (saved !== true) return;
        this.snackBar.open('Changes saved.', undefined, { duration: 3000 });
        this.load();
      });
  }

  protected confirmDelete(assignment: Assignment): void {
    const data: ConfirmDialogData = {
      title: `Delete "${assignment.title}"?`,
      message: ["This can't be undone. XP you earned for it stays."],
      confirmLabel: 'Delete assignment',
    };
    this.dialog
      .open(ConfirmDialogComponent, { data, width: '440px' })
      .afterClosed()
      .subscribe((confirmed) => {
        if (confirmed !== true) return;
        this.change(assignment, this.assignmentsService.delete(assignment.id), "Couldn't delete it.", () =>
          `"${assignment.title}" deleted.`,
        );
      });
  }

  protected load(): void {
    this.loadError.set(null);
    this.assignmentsService.list().subscribe({
      next: (assignments) => {
        this.assignments.set(assignments);
        this.reminders.show(assignments);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your assignments. Please try again."));
        this.loading.set(false);
      },
    });
  }

  /** Runs one change to a row, with its buttons off meanwhile, then says what happened and reloads the list. */
  private change<T>(
    assignment: Assignment,
    request: Observable<T>,
    failure: string,
    success: (result: T) => string,
  ): void {
    this.busyId.set(assignment.id);
    request.subscribe({
      next: (result) => {
        this.busyId.set(null);
        this.snackBar.open(success(result), undefined, { duration: 4000 });
        this.load();
      },
      error: (error) => {
        this.busyId.set(null);
        this.fail(error, `${failure} Please try again.`);
        this.load(); // it may have been changed or deleted on another device
      },
    });
  }

  private fail(error: unknown, fallback: string): void {
    this.snackBar.open(apiErrorMessage(error, fallback), 'OK', { duration: 6000 });
  }
}
