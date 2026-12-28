import { Routes } from '@angular/router';
import { authGuard } from '../core/auth/auth.guard';
import { needsSetup, needsSubjects } from '../core/auth/setup.guard';
import { LoginComponent } from '../features/auth/login/login.component';

export const routes: Routes = [
  { path: 'login', component: LoginComponent },
  // Every signed-in page goes under the shell, so the guard and the Logout toolbar cover it.
  {
    path: '',
    // Loaded after sign-in, which keeps the login page small.
    loadComponent: () => import('../core/layout/shell/shell.component').then((m) => m.ShellComponent),
    canActivate: [authGuard],
    children: [
      {
        path: 'dashboard',
        canActivate: [needsSubjects],
        loadComponent: () => import('../features/dashboard/pages/dashboard.page').then((m) => m.DashboardPage),
      },
      {
        path: 'subjects',
        loadChildren: () => import('../features/subjects/subjects.routes').then((m) => m.SUBJECTS_ROUTES),
      },
      {
        path: 'timetable',
        loadComponent: () => import('../features/subjects/pages/timetable.page').then((m) => m.TimetablePage),
      },
      {
        path: 'assignments',
        loadChildren: () => import('../features/assignments/assignments.routes').then((m) => m.ASSIGNMENTS_ROUTES),
      },
      {
        path: 'attendance',
        loadChildren: () => import('../features/attendance/attendance.routes').then((m) => m.ATTENDANCE_ROUTES),
      },
      {
        path: 'planner',
        loadChildren: () => import('../features/planner/planner.routes').then((m) => m.PLANNER_ROUTES),
      },
      {
        path: 'notes',
        loadChildren: () => import('../features/notes/notes.routes').then((m) => m.NOTES_ROUTES),
      },
      {
        path: 'reports',
        loadChildren: () => import('../features/reports/reports.routes').then((m) => m.REPORTS_ROUTES),
      },
      {
        path: 'profile',
        loadComponent: () => import('../features/profile/pages/profile.page').then((m) => m.ProfilePage),
      },
      {
        path: 'setup',
        canActivate: [needsSetup],
        loadComponent: () => import('../features/subjects/pages/setup.page').then((m) => m.SetupPage),
      },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
    ],
  },
  { path: '**', redirectTo: '' },
];
