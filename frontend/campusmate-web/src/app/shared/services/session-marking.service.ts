import { Injectable, inject, signal } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';

import { StudySession } from '../models/study-session.model';
import { apiErrorMessage } from '../utils/api-error';
import { rewardText } from '../utils/rewards';
import { StudySessionsService } from './study-sessions.service';

/**
 * Marks sessions completed or missed and says what happened. It is a service because "Try again" must still
 * work after the session's buttons have gone from the page.
 */
@Injectable({ providedIn: 'root' })
export class SessionMarkingService {
  private readonly sessions = inject(StudySessionsService);
  private readonly snackBar = inject(MatSnackBar);

  /** The ids of the sessions being saved. */
  readonly busy = signal<ReadonlySet<string>>(new Set());
  /** The missed session whose plan is being made again, which can take up to a minute. */
  readonly replanning = signal<string | null>(null);

  complete(session: StudySession, afterChange: () => void): void {
    this.setBusy(session.id, true);
    this.sessions.complete(session.id).subscribe({
      next: ({ reward }) => {
        this.setBusy(session.id, false);
        this.say(`${session.subject_name} session completed. ${rewardText(reward)}`.trim());
        afterChange();
      },
      error: (error) => {
        this.setBusy(session.id, false);
        this.say(apiErrorMessage(error, "Couldn't mark the session. Please try again."));
        afterChange(); // it may have been marked on another device
      },
    });
  }

  miss(session: StudySession, afterChange: () => void): void {
    this.setBusy(session.id, true);
    this.replanning.set(session.id);
    this.sessions.miss(session.id).subscribe({
      next: ({ replanned, message }) => {
        this.finishMissing(session.id);
        if (replanned) this.say('Marked missed. Your plan has been updated.');
        else this.offerRetry(message ?? "Marked missed, but your plan couldn't be updated.", session, afterChange);
        afterChange();
      },
      error: (error) => {
        this.finishMissing(session.id);
        this.offerRetry(apiErrorMessage(error, "Couldn't mark the session."), session, afterChange);
        afterChange();
      },
    });
  }

  /** Stays on screen until it is used or replaced. Sending the same request again is safe. */
  private offerRetry(message: string, session: StudySession, afterChange: () => void): void {
    this.snackBar
      .open(message, 'Try again')
      .onAction()
      .subscribe(() => this.miss(session, afterChange));
  }

  private say(message: string): void {
    this.snackBar.open(message, undefined, { duration: 5000 });
  }

  private finishMissing(id: string): void {
    this.setBusy(id, false);
    this.replanning.set(null);
  }

  private setBusy(id: string, busy: boolean): void {
    this.busy.update((ids) => new Set(busy ? [...ids, id] : [...ids].filter((other) => other !== id)));
  }
}
