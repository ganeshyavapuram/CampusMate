import { Routes } from '@angular/router';

export const NOTES_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./pages/notes.page').then((m) => m.NotesPage) },
];
