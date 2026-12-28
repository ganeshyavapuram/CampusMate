import { Component, OnInit, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';

import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { ClassSlot } from '../../../shared/models/timetable.model';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { TodaysClassesComponent } from '../components/todays-classes.component';
import { DashboardService } from '../services/dashboard.service';

@Component({
  selector: 'app-dashboard-page',
  imports: [MatCardModule, LoadStateComponent, TodaysClassesComponent],
  templateUrl: './dashboard.page.html',
  styleUrl: './dashboard.page.css',
})
export class DashboardPage implements OnInit {
  private readonly dashboard = inject(DashboardService);

  protected readonly titles = ["Today's study sessions", 'Pending assignments', 'Upcoming exams', 'Attendance'];
  protected readonly classes = signal<ClassSlot[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    this.dashboard.todaysClasses().subscribe({
      next: (classes) => {
        this.classes.set(classes);
        this.loading.set(false);
      },
      error: (error) => {
        this.loadError.set(apiErrorMessage(error, "Couldn't load today's classes. Please try again."));
        this.loading.set(false);
      },
    });
  }
}
