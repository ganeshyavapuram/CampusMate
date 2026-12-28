import { HttpClient, HttpErrorResponse, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ErrorHandler } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { environment } from '../../../environments/environment';
import { AuthService } from '../auth/auth.service';
import { AppErrorHandler } from './app-error-handler';
import { errorInterceptor } from './error.interceptor';
import { NoticeService } from './notice.service';

describe('error handling', () => {
  const url = `${environment.apiBaseUrl}/subjects`;
  const signOut = vi.fn(() => Promise.resolve());
  const show = vi.fn(() => Promise.resolve());

  beforeEach(() => {
    signOut.mockClear();
    show.mockClear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([errorInterceptor])),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: AuthService, useValue: { signOut } },
        { provide: NoticeService, useValue: { show } },
        { provide: ErrorHandler, useClass: AppErrorHandler },
      ],
    });
  });

  function fail(requestUrl: string, status: number): number | undefined {
    let received: number | undefined;
    TestBed.inject(HttpClient)
      .get(requestUrl)
      .subscribe({ error: (error: HttpErrorResponse) => (received = error.status) });
    TestBed.inject(HttpTestingController).expectOne(requestUrl).flush(null, { status, statusText: 'x' });
    return received;
  }

  it('signs out and opens the login page after a 401', async () => {
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    expect(fail(url, 401)).toBe(401);
    await vi.waitFor(() => expect(show).toHaveBeenCalledWith('Your session has ended. Please sign in again.'));
    expect(signOut).toHaveBeenCalledOnce();
    expect(navigate).toHaveBeenCalledWith(['/login'], { replaceUrl: true });
  });

  it('leaves every other failure to the page, and other hosts alone', () => {
    expect(fail(url, 500)).toBe(500);
    expect(fail('https://example.com/data', 401)).toBe(401);
    expect(signOut).not.toHaveBeenCalled();
    expect(show).not.toHaveBeenCalled();
  });

  describe('an error no page handled', () => {
    beforeEach(() => vi.spyOn(console, 'error').mockImplementation(() => undefined));
    afterEach(() => vi.restoreAllMocks());

    it("shows the server's message", () => {
      const error = new HttpErrorResponse({ status: 409, error: { detail: 'Already there.' } });
      TestBed.inject(ErrorHandler).handleError(error);
      expect(show).toHaveBeenCalledWith('Already there.');
    });

    it('shows a general message for anything else, once for a burst of errors', () => {
      const handler = TestBed.inject(ErrorHandler);
      handler.handleError(new Error('internal detail'));
      handler.handleError(new Error('internal detail'));
      expect(show).toHaveBeenCalledExactlyOnceWith('Something went wrong. Please try again.');
    });
  });
});
