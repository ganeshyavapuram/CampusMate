import { Routes } from '@angular/router';

export const ASSIGNMENTS_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./pages/assignments.page').then((m) => m.AssignmentsPage) },
];
