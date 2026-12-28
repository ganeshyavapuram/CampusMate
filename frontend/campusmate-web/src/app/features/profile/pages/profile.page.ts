import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { forkJoin } from 'rxjs';

import { Profile, UserService } from '../../../core/user/user.service';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { AccountSettingsComponent } from '../components/account-settings.component';
import { Rewards } from '../models/rewards.model';
import { RewardsService } from '../services/rewards.service';

/** The student's own details, level, streak and badges (US-038), and account settings (US-003). */
@Component({
  selector: 'app-profile-page',
  imports: [DatePipe, MatCardModule, MatIconModule, MatProgressBarModule, AccountSettingsComponent, LoadStateComponent],
  templateUrl: './profile.page.html',
  styleUrl: './profile.page.css',
})
export class ProfilePage implements OnInit {
  private readonly userService = inject(UserService);
  private readonly rewardsService = inject(RewardsService);

  protected readonly data = signal<{ profile: Profile; rewards: Rewards } | null>(null);
  protected readonly loadError = signal<string | null>(null);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loadError.set(null);
    forkJoin({ profile: this.userService.profile(), rewards: this.rewardsService.get() }).subscribe({
      next: (data) => this.data.set(data),
      error: (error) => this.loadError.set(apiErrorMessage(error, "Couldn't load your profile. Please try again.")),
    });
  }
}
