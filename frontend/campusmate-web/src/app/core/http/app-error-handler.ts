import { ErrorHandler, Injectable, inject } from '@angular/core';

import { apiErrorMessage } from '../../shared/utils/api-error';
import { NoticeService } from './notice.service';

const QUIET_MS = 5000;

/** The last safety net: an error no page handled is logged and shown, so nothing fails without a word. */
@Injectable()
export class AppErrorHandler extends ErrorHandler {
  private readonly notice = inject(NoticeService);
  private lastShown = -QUIET_MS;

  override handleError(error: unknown): void {
    super.handleError(error);
    // An error while drawing the page can repeat with every redraw, and the message itself redraws the page.
    const now = performance.now();
    if (now - this.lastShown < QUIET_MS) return;
    this.lastShown = now;
    void this.notice.show(apiErrorMessage(error, 'Something went wrong. Please try again.')).catch(() => undefined);
  }
}
