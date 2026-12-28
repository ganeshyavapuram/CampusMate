import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';

import { SubjectsService } from '../../shared/services/subjects.service';
import { needsSetup, needsSubjects } from './setup.guard';

describe('setup guards', () => {
  async function run(guard: CanActivateFn, subjects: Observable<unknown[]>): Promise<string | true> {
    TestBed.configureTestingModule({
      providers: [{ provide: SubjectsService, useValue: { list: () => subjects } }],
    });
    const result = await firstValueFrom(
      TestBed.runInInjectionContext(() =>
        guard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot),
      ) as Observable<true | UrlTree>,
    );
    return result === true ? true : TestBed.inject(Router).serializeUrl(result);
  }

  it('sends a student without subjects from the dashboard to setup', async () => {
    expect(await run(needsSubjects, of([]))).toBe('/setup');
  });

  it('opens the dashboard once there is a subject', async () => {
    expect(await run(needsSubjects, of([{}]))).toBe(true);
  });

  it('shows setup only to a student without subjects', async () => {
    expect(await run(needsSetup, of([]))).toBe(true);
    TestBed.resetTestingModule();
    expect(await run(needsSetup, of([{}]))).toBe('/dashboard');
  });

  it('opens the page when the subjects cannot be loaded, so it can show the error', async () => {
    expect(await run(needsSubjects, throwError(() => new Error('offline')))).toBe(true);
  });
});
