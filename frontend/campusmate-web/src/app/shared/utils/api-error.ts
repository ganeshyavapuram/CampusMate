import { HttpErrorResponse } from '@angular/common/http';

/**
 * The message to show for a failed API call. The back end's own messages (a string "detail", such as
 * 'You already have a subject called "DBMS".') are shown as they are; anything else gets the fallback.
 */
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof HttpErrorResponse) {
    if (error.status === 0) {
      return "Can't reach CampusMate right now. Check your connection and try again.";
    }
    const detail: unknown = error.error?.detail;
    if (typeof detail === 'string' && detail.trim()) {
      return detail;
    }
  }
  return fallback;
}
