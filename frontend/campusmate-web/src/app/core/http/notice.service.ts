import { Injectable, Injector, inject } from '@angular/core';

/**
 * Shows a short message at the bottom of the screen, from code that runs before any page has opened.
 * The snack bar is loaded only when it is needed, which keeps the login page small.
 */
@Injectable({ providedIn: 'root' })
export class NoticeService {
  private readonly injector = inject(Injector);

  async show(message: string): Promise<void> {
    const { MatSnackBar } = await import('@angular/material/snack-bar');
    this.injector.get(MatSnackBar).open(message, 'OK', { duration: 6000 });
  }
}
