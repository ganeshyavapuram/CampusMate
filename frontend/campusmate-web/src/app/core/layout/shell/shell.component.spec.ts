import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { AuthService } from '../../auth/auth.service';
import { ShellComponent } from './shell.component';

describe('ShellComponent', () => {
  let fixture: ComponentFixture<ShellComponent>;
  const authService = { signOut: vi.fn() };

  beforeEach(async () => {
    authService.signOut.mockReset().mockResolvedValue(undefined);
    await TestBed.configureTestingModule({
      imports: [ShellComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: AuthService, useValue: authService },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(ShellComponent);
    fixture.detectChanges();
  });

  it('shows a Logout button in the toolbar', () => {
    const button = (fixture.nativeElement as HTMLElement).querySelector('mat-toolbar .logout-btn');
    expect(button?.textContent).toContain('Logout');
  });

  it('signs out and returns to /login when Logout is clicked', async () => {
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);

    ((fixture.nativeElement as HTMLElement).querySelector('.logout-btn') as HTMLButtonElement).click();
    await fixture.whenStable();

    expect(authService.signOut).toHaveBeenCalledTimes(1);
    expect(navigate).toHaveBeenCalledWith(['/login'], { replaceUrl: true });
  });

  it('links to every page, in the toolbar and in the menu for narrow screens', () => {
    const element = fixture.nativeElement as HTMLElement;
    const labels = [...element.querySelectorAll('.main-nav a')].map((a) => a.textContent?.trim());
    expect(labels).toEqual(expect.arrayContaining(['Dashboard', 'Subjects', 'Assignments', 'Attendance']));

    const items = [...element.querySelectorAll('.toolbar-menu .label')].map((a) => a.textContent?.trim());
    expect(items).toEqual(labels);
  });

  it('expands the toolbar, and closes it with the button, Escape, the page behind it or a link', () => {
    const element = fixture.nativeElement as HTMLElement;
    const button = element.querySelector<HTMLButtonElement>('.menu-btn')!;
    const menu = element.querySelector<HTMLElement>('.toolbar-menu')!;
    vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    const act = (action: () => void) => {
      action();
      fixture.detectChanges();
    };
    expect(menu.hidden).toBe(true);
    const ways = [
      () => button.click(),
      () => menu.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })),
      () => element.querySelector<HTMLElement>('.backdrop')!.click(),
      () => menu.querySelector('a')!.click(),
    ];
    for (const close of ways) {
      act(() => button.click());
      expect(menu.hidden).toBe(false);
      expect(button.getAttribute('aria-expanded')).toBe('true');
      act(close);
      expect(menu.hidden).toBe(true);
    }
  });
});
