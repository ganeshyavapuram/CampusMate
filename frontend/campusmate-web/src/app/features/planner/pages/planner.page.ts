import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';
import { forkJoin, switchMap } from 'rxjs';

import { UserService } from '../../../core/user/user.service';
import { AiProgressComponent } from '../../../shared/components/ai-progress/ai-progress.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { SessionActionsComponent } from '../../../shared/components/session-actions/session-actions.component';
import { SessionStatusComponent } from '../../../shared/components/session-status/session-status.component';
import { StudySession } from '../../../shared/models/study-session.model';
import { Subject } from '../../../shared/models/subject.model';
import { StudySessionsService } from '../../../shared/services/study-sessions.service';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { PlanFormComponent, PlanRequest } from '../components/plan-form.component';
import { PlannerService } from '../services/planner.service';

@Component({
  selector: 'app-planner-page',
  imports: [
    DatePipe,
    RouterLink,
    MatCardModule,
    AiProgressComponent,
    LoadStateComponent,
    PlanFormComponent,
    SessionActionsComponent,
    SessionStatusComponent,
  ],
  templateUrl: './planner.page.html',
  styleUrl: './planner.page.css',
})
export class PlannerPage implements OnInit {
  private readonly subjectsService = inject(SubjectsService);
  private readonly userService = inject(UserService);
  private readonly sessionsService = inject(StudySessionsService);
  private readonly planner = inject(PlannerService);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly savedHours = signal<number | null>(null);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly planError = signal<string | null>(null);
  protected readonly sessions = signal<StudySession[]>([]);
  protected readonly days = computed(() => {
    const byDate = new Map<string, StudySession[]>();
    for (const session of this.sessions()) {
      byDate.set(session.scheduled_date, [...(byDate.get(session.scheduled_date) ?? []), session]);
    }
    return [...byDate].map(([date, sessions]) => ({ date, sessions }));
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    forkJoin({
      subjects: this.subjectsService.list(),
      profile: this.userService.profile(),
      sessions: this.sessionsService.list(),
    }).subscribe({
      next: ({ subjects, profile, sessions }) => {
        this.sessions.set(sessions);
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

  protected readonly reloadSessions = (): void => {
    this.sessionsService.list().subscribe({
      next: (sessions) => this.sessions.set(sessions),
      error: () => this.load(), // shows the problem, with "Try again"
    });
  };

  protected submit(request: PlanRequest): void {
    this.busy.set(true);
    this.planError.set(null);
    // The hours are saved first, so they are kept even if the AI can't make a plan.
    this.userService
      .update({ daily_study_hours: request.daily_hours })
      .pipe(switchMap(() => this.planner.generate(request)))
      .subscribe({
        next: (sessions) => {
          this.busy.set(false);
          this.sessions.set(sessions);
          this.snackBar.open('Your timetable is ready.', undefined, { duration: 3000 });
        },
        error: (error) => {
          this.busy.set(false);
          this.planError.set(apiErrorMessage(error, "Couldn't make a timetable. Please try again."));
        },
      });
  }
}
