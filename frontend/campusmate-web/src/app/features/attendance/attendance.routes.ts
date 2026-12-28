import { Routes } from '@angular/router';

export const ATTENDANCE_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./pages/attendance.page').then((m) => m.AttendancePage) },
];
