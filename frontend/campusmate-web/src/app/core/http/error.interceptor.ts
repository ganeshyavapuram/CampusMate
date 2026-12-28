import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthService } from '../auth/auth.service';
import { NoticeService } from './notice.service';

/**
 * A 401 from our API means the sign-in is no longer valid: sign out and go to /login.
 *
 * Other failures are passed on. The page that made the request says what went wrong, next to what failed; what a
 * page forgets reaches AppErrorHandler. Showing them here too would show each message twice.
 */
export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(environment.apiBaseUrl)) return next(req);
  const authService = inject(AuthService);
  const router = inject(Router);
  const notice = inject(NoticeService);

  return next(req).pipe(
    catchError((error: unknown) => {
      if (error instanceof HttpErrorResponse && error.status === 401 && !router.url.startsWith('/login')) {
        void authService
          .signOut()
          .then(() => router.navigate(['/login'], { replaceUrl: true }))
          .then(() => notice.show('Your session has ended. Please sign in again.'));
      }
      return throwError(() => error);
    }),
  );
};
