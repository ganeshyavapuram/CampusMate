import { Router } from '@angular/router';
import { TestBed } from '@angular/core/testing';

import { PageHarness } from '../../../shared/testing/page-harness';
import { SetupPage } from './setup.page';

describe('SetupPage', () => {
  const timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const finish = (page: PageHarness<SetupPage>) => page.get<HTMLButtonElement>('finish');

  function render(): { page: PageHarness<SetupPage>; navigate: ReturnType<typeof vi.spyOn> } {
    const page = new PageHarness(SetupPage);
    return { page, navigate: vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true) };
  }

  /** Lets the page go on to its next request. */
  async function settle(page: PageHarness<SetupPage>): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve));
    page.fixture.detectChanges();
  }

  it('keeps Finish disabled until a subject has a name', () => {
    const { page } = render();
    expect(finish(page).disabled).toBe(true);
    page.type('name-input', '  ');
    expect(finish(page).disabled).toBe(true);
    page.type('name-input', 'DBMS');
    expect(finish(page).disabled).toBe(false);
  });

  it('saves every subject, the hours and the time zone, then opens the dashboard', async () => {
    const { page, navigate } = render();
    page.type('name-input', ' DBMS ');
    page.type('exam-input', '2099-01-15');
    page.click('weak-checkbox');
    page.click('add-row');
    const second = page.get<HTMLInputElement>('name-input', 1);
    second.value = 'Java';
    second.dispatchEvent(new Event('input'));
    page.type('hours-input', '3.5');
    page.submit('setup-form');

    expect(page.reply('POST', '/subjects', {}, 201).request.body).toEqual({
      name: 'DBMS',
      exam_date: '2099-01-15',
      is_weak_subject: true,
    });
    await settle(page);
    expect(page.reply('POST', '/subjects', {}, 201).request.body.name).toBe('Java');
    await settle(page);
    expect(page.reply('PATCH', '/users/me', {}).request.body).toEqual({ daily_study_hours: 3.5, time_zone: timeZone });
    await settle(page);
    expect(navigate).toHaveBeenCalledWith(['/dashboard']);
  });

  it('does not add a saved subject again when a later step is retried', async () => {
    const { page, navigate } = render();
    page.type('name-input', 'DBMS');
    page.submit('setup-form');
    page.reply('POST', '/subjects', {}, 201);
    await settle(page);
    page.reply('PATCH', '/users/me', null, 500);
    await settle(page);
    expect(page.text('setup-error')).toBe("Couldn't save your study hours. Please try again.");
    expect(navigate).not.toHaveBeenCalled();

    expect(finish(page).disabled).toBe(false);
    page.submit('setup-form');
    page.reply('PATCH', '/users/me', {});
    await settle(page);
    expect(navigate).toHaveBeenCalled();
    page.expectNoRequests();
  });

  it.each(['0', '12.5', '1.25', ''])('refuses %s hours', (hours) => {
    const { page } = render();
    page.type('name-input', 'DBMS');
    page.type('hours-input', hours);
    page.submit('setup-form');
    page.expectNoRequests();
    expect(page.text()).toContain('Choose 0.5 to 12 hours, in half hours.');
  });
});
