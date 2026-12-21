import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, TestRequest, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../../../environments/environment';
import { DashboardPage } from './dashboard.page';

describe('DashboardPage', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DashboardPage],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function render(respondHealth: (req: TestRequest) => void, respondMe: (req: TestRequest) => void): HTMLElement {
    const fixture = TestBed.createComponent(DashboardPage);
    fixture.detectChanges();
    respondHealth(http.expectOne(`${environment.apiBaseUrl}/health`));
    respondMe(http.expectOne(`${environment.apiBaseUrl}/me`));
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  const text = (el: HTMLElement, testId: string) => el.querySelector(`[data-testid="${testId}"]`)?.textContent;
  const ok = (req: TestRequest) => req.flush({ status: 'ok' });
  const meOk = (req: TestRequest) => req.flush({ uid: 'student-123' });

  it('shows the status returned by the back end', () => {
    expect(text(render(ok, meOk), 'backend-status')).toBe('ok');
  });

  it('says the back end is unreachable when the request fails', () => {
    const el = render((req) => req.error(new ProgressEvent('error')), meOk);
    expect(text(el, 'backend-status')).toBe('unreachable');
  });

  it('shows the account id the back end verified', () => {
    expect(text(render(ok, meOk), 'account-id')).toBe('student-123');
  });

  it('says "not verified" when the back end rejects the token', () => {
    const el = render(ok, (req) => req.flush({ detail: 'Not signed in.' }, { status: 401, statusText: 'Unauthorized' }));
    expect(text(el, 'account-id')).toBe('not verified');
  });
});
