import { Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { MatToolbarModule } from '@angular/material/toolbar';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from '../../auth/auth.service';
import { ReminderBellComponent } from './reminder-bell.component';

/** Toolbar and page area shown on every signed-in screen. */
@Component({
  selector: 'app-shell',
  imports: [
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    MatToolbarModule,
    MatButtonModule,
    MatIconModule,
    MatMenuModule,
    ReminderBellComponent,
  ],
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.css',
})
export class ShellComponent {
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly links = [
    { path: '/dashboard', label: 'Dashboard', icon: 'home' },
    { path: '/subjects', label: 'Subjects', icon: 'menu_book' },
    { path: '/timetable', label: 'Timetable', icon: 'calendar_view_week' },
    { path: '/assignments', label: 'Assignments', icon: 'assignment' },
    { path: '/attendance', label: 'Attendance', icon: 'how_to_reg' },
    { path: '/planner', label: 'Planner', icon: 'event_note' },
    { path: '/notes', label: 'Notes', icon: 'description' },
    { path: '/reports', label: 'Reports', icon: 'bar_chart' },
    { path: '/profile', label: 'Profile', icon: 'person' },
  ];

  async logout(): Promise<void> {
    await this.authService.signOut();
    await this.router.navigate(['/login'], { replaceUrl: true });
  }
}
