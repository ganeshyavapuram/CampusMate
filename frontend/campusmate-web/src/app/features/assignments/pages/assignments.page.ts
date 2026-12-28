import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal, viewChild } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';

import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { rewardText } from '../../../shared/utils/rewards';
import { AssignmentFormComponent } from '../components/assignment-form.component';
import { Assignment, AssignmentInput } from '../models/assignment.model';
import { AssignmentsService } from '../services/assignments.service';

@Component({
  selector: 'app-assignments-page',
  imports: [DatePipe, RouterLink, MatButtonModule, MatCardModule, LoadStateComponent, AssignmentFormComponent],
  templateUrl: './assignments.page.html',
})
export class AssignmentsPage implements OnInit {
  private readonly assignmentsService = inject(AssignmentsService);

  private readonly subjectsService = inject(SubjectsService);
  private readonly snackBar = inject(MatSnackBar);
  private readonly form = viewChild(AssignmentFormComponent);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly subjectsLoaded = signal(false);
  protected readonly saving = signal(false);
  protected readonly assignments = signal<Assignment[]>([]);
  protected readonly busyId = signal<string | null>(null);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);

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
    this.busyId.set(assignment.id);
    this.assignmentsService.complete(assignment.id).subscribe({
      next: ({ reward }) => {
        this.busyId.set(null);
        this.snackBar.open(`"${assignment.title}" completed. ${rewardText(reward)}`.trim(), undefined, {
          duration: 4000,
        });
        this.load();
      },
      error: (error) => {
        this.busyId.set(null);
        this.fail(error, "Couldn't mark it complete. Please try again.");
      },
    });
  }

  protected load(): void {
    this.loadError.set(null);
    this.assignmentsService.list().subscribe({
      next: (assignments) => {
        this.assignments.set(assignments);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load your assignments. Please try again."));
        this.loading.set(false);
      },
    });
  }

  private fail(error: unknown, fallback: string): void {
    this.snackBar.open(apiErrorMessage(error, fallback), 'OK', { duration: 6000 });
  }
}
