import { Component, ElementRef, inject, signal, viewChild } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatToolbarModule } from '@angular/material/toolbar';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { play } from '../../../shared/utils/motion';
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
    ReminderBellComponent,
  ],
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.css',
  host: { '(document:keydown.escape)': 'close()' },
})
export class ShellComponent {
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);
  private readonly menu = viewChild.required<ElementRef<HTMLElement>>('menu');

  /** Whether the toolbar is expanded to show every link, on screens where they don't fit in one line. */
  protected readonly open = signal(false);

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

  protected toggle(): void {
    this.open.update((open) => !open);
    if (!this.open()) return;
    const links = [...this.menu().nativeElement.children];
    links.forEach((link, i) => {
      void play(
        link,
        { opacity: [0, 1], transform: ['translateY(-8px)', 'none'] },
        { duration: 0.16, delay: i * 0.015 },
      );
    });
  }

  protected close(): void {
    this.open.set(false);
  }

  async logout(): Promise<void> {
    await this.authService.signOut();
    await this.router.navigate(['/login'], { replaceUrl: true });
  }
}
