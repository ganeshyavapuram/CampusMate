import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';

import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { Assignment } from '../models/assignment.model';
import { AssignmentsService } from '../services/assignments.service';

@Component({
  selector: 'app-assignments-page',
  imports: [DatePipe, LoadStateComponent],
  templateUrl: './assignments.page.html',
})
export class AssignmentsPage implements OnInit {
  private readonly assignmentsService = inject(AssignmentsService);

  protected readonly assignments = signal<Assignment[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);

  ngOnInit(): void {
    this.load();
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
}
