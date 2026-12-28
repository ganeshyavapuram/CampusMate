import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';

import { SubjectsService } from '../../shared/services/subjects.service';

/** Sends a student without any subjects to /setup instead of an empty dashboard (US-004). */
export const needsSubjects: CanActivateFn = () => {
  const router = inject(Router);
  return hasSubjects().pipe(map((has) => has !== false || router.createUrlTree(['/setup'])));
};

/** Setup is for a first visit only: anyone with a subject goes to the dashboard. */
export const needsSetup: CanActivateFn = () => {
  const router = inject(Router);
  return hasSubjects().pipe(map((has) => has !== true || router.createUrlTree(['/dashboard'])));
};

/** Null when the back end can't say. The page then opens and shows the problem itself. */
function hasSubjects() {
  return inject(SubjectsService)
    .list()
    .pipe(
      map((subjects): boolean | null => subjects.length > 0),
      catchError(() => of(null)),
    );
}
