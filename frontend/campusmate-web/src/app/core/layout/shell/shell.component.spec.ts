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

    element.querySelector<HTMLButtonElement>('.menu-btn')!.click();
    fixture.detectChanges();
    const items = [...document.querySelectorAll('a[mat-menu-item] span span')].map((a) => a.textContent?.trim());
    expect(items).toEqual(labels);
  });
});
