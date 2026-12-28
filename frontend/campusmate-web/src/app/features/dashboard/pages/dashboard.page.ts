import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

import { AttendanceStatusComponent } from '../../../shared/components/attendance-status/attendance-status.component';
import { DeadlineChipComponent } from '../../../shared/components/deadline-chip/deadline-chip.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { DailySuggestionComponent } from '../components/daily-suggestion.component';
import { TodaysClassesComponent } from '../components/todays-classes.component';
import { UnmarkedSessionsComponent } from '../components/unmarked-sessions.component';
import { Dashboard } from '../models/dashboard.model';
import { DashboardService } from '../services/dashboard.service';

/** The student's day at a glance (US-008). */
@Component({
  selector: 'app-dashboard-page',
  imports: [
    DatePipe,
    RouterLink,
    MatCardModule,
    MatIconModule,
    AttendanceStatusComponent,
    DailySuggestionComponent,
    DeadlineChipComponent,
    LoadStateComponent,
    TodaysClassesComponent,
    UnmarkedSessionsComponent,
  ],
  templateUrl: './dashboard.page.html',
  styleUrl: './dashboard.page.css',
})
export class DashboardPage implements OnInit {
  private readonly dashboard = inject(DashboardService);

  /** Pending assignments listed before "See all". */
  protected readonly shown = 5;
  protected readonly data = signal<Dashboard | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly overdue = computed(
    () => this.data()?.pending_assignments.filter((assignment) => assignment.is_overdue).length ?? 0,
  );
  protected readonly nothingLogged = computed(() => {
    const attendance = this.data()?.attendance ?? [];
    return attendance.length > 0 && attendance.every((summary) => summary.status === 'none');
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    this.dashboard.get().subscribe({
      next: (data) => this.data.set(data),
      error: (error) =>
        this.loadError.set(apiErrorMessage(error, "Couldn't load your dashboard. Please try again.")),
    });
  }
}
