import { Routes } from '@angular/router';

const loadComponent = () => import('./pages/reports.page').then((m) => m.ReportsPage);

export const REPORTS_ROUTES: Routes = [
  { path: '', redirectTo: 'weekly', pathMatch: 'full' },
  {
    path: ':name',
    canMatch: [(_: unknown, segments: { path: string }[]) => NAMES.has(segments[0].path)],
    loadComponent,
  },
];

const NAMES = new Set(['weekly', 'attendance', 'assignments', 'notes']);
