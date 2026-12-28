import { Component, OnInit, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar } from '@angular/material/snack-bar';
import { RouterLink } from '@angular/router';
import { Observable, forkJoin, switchMap } from 'rxjs';

import { UserService } from '../../../core/user/user.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { AiProgressComponent } from '../../../shared/components/ai-progress/ai-progress.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { StudySession } from '../../../shared/models/study-session.model';
import { Subject } from '../../../shared/models/subject.model';
import { StudySessionsService } from '../../../shared/services/study-sessions.service';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { PlanFormComponent, PlanRequest } from '../components/plan-form.component';
import { WeekViewComponent } from '../components/week-view.component';
import { PlannerService } from '../services/planner.service';

@Component({
  selector: 'app-planner-page',
  imports: [
    RouterLink,
    MatButtonModule,
    MatCardModule,
    MatIconModule,
    AiProgressComponent,
    LoadStateComponent,
    PlanFormComponent,
    WeekViewComponent,
    EmptyStateComponent,
  ],
  templateUrl: './planner.page.html',
  styleUrl: './planner.page.css',
})
export class PlannerPage implements OnInit {
  private readonly subjectsService = inject(SubjectsService);
  private readonly userService = inject(UserService);
  private readonly sessionsService = inject(StudySessionsService);
  private readonly planner = inject(PlannerService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);

  protected readonly subjects = signal<Subject[]>([]);
  protected readonly savedHours = signal<number | null>(null);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly planError = signal<string | null>(null);
  protected readonly sessions = signal<StudySession[]>([]);
  /** What "Try again" repeats. */
  private lastAttempt: Observable<StudySession[]> | null = null;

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
    // The hours are saved first, so they are kept even if the AI can't make a plan.
    this.makePlan(
      this.userService
        .update({ daily_study_hours: request.daily_hours })
        .pipe(switchMap(() => this.planner.generate(request))),
    );
  }

  protected confirmRegenerate(): void {
    this.planner.regeneratePreview().subscribe({
      next: ({ sessions_to_replace: count }) => {
        const data: ConfirmDialogData = {
          title: 'Regenerate your plan?',
          message: [
            count === 0
              ? 'No planned sessions will be replaced.'
              : `${count} planned ${count === 1 ? 'session' : 'sessions'} from today on will be replaced.`,
            'Completed and missed sessions stay. The new plan uses your current subjects, exam dates and saved hours.',
          ],
          confirmLabel: 'Regenerate',
        };
        this.dialog
          .open(ConfirmDialogComponent, { data, width: '440px' })
          .afterClosed()
          .subscribe((confirmed) => {
            if (confirmed === true) this.makePlan(this.planner.regenerate());
          });
      },
      error: (error) =>
        this.snackBar.open(apiErrorMessage(error, "Couldn't check your plan. Please try again."), 'OK', {
          duration: 6000,
        }),
    });
  }

  protected retry(): void {
    if (this.lastAttempt) this.makePlan(this.lastAttempt);
  }

  private makePlan(attempt: Observable<StudySession[]>): void {
    this.lastAttempt = attempt;
    this.busy.set(true);
    this.planError.set(null);
    attempt.subscribe({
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
