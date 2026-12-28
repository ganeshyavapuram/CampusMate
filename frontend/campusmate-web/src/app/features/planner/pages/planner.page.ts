import { Component, OnInit, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { UserService } from '../../../core/user/user.service';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { PlanFormComponent, PlanRequest } from '../components/plan-form.component';

@Component({
  selector: 'app-planner-page',
  imports: [RouterLink, MatCardModule, LoadStateComponent, PlanFormComponent],
  templateUrl: './planner.page.html',
})
export class PlannerPage implements OnInit {
  private readonly subjectsService = inject(SubjectsService);
  private readonly userService = inject(UserService);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly savedHours = signal<number | null>(null);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly busy = signal(false);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    forkJoin({ subjects: this.subjectsService.list(), profile: this.userService.profile() }).subscribe({
      next: ({ subjects, profile }) => {
        this.subjects.set(subjects);
        this.savedHours.set(profile.daily_study_hours);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load the planner. Please try again."));
        this.loading.set(false);
      },
    });
  }

  protected submit(request: PlanRequest): void {
    this.busy.set(true);
    this.userService.update({ daily_study_hours: request.daily_hours }).subscribe({
      next: () => {
        this.busy.set(false);
        this.snackBar.open('Study hours saved.', undefined, { duration: 3000 });
      },
      error: (error) => {
        this.busy.set(false);
        this.snackBar.open(apiErrorMessage(error, "Couldn't save your study hours. Please try again."), 'OK', {
          duration: 6000,
        });
      },
    });
  }
}
