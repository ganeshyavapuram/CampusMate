import { Routes } from '@angular/router';

export const NOTES_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./pages/notes.page').then((m) => m.NotesPage) },
  { path: ':id', loadComponent: () => import('./pages/note.page').then((m) => m.NotePage) },
  { path: ':id/quiz', loadComponent: () => import('./pages/quiz.page').then((m) => m.QuizPage) },
];
