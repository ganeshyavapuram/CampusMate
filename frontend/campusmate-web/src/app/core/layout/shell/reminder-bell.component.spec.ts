import { TestBed } from '@angular/core/testing';

import { Assignment } from '../../../shared/models/assignment.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { RemindersService } from '../../reminders/reminders.service';
import { ReminderBellComponent } from './reminder-bell.component';

const later = {
  id: 'a1',
  title: 'Essay',
  due_date: '2026-10-29',
  is_due_soon: false,
  is_overdue: false,
} as Assignment;
const tomorrow = { ...later, id: 'a2', title: 'ER diagram', due_date: '2026-10-20', is_due_soon: true };
const overdue = { ...later, id: 'a3', title: 'Lab record', due_date: '2026-10-18', is_overdue: true };

describe('ReminderBellComponent', () => {
  function render(assignments: Assignment[]): PageHarness<ReminderBellComponent> {
    const page = new PageHarness(ReminderBellComponent);
    page.reply('GET', '/assignments?status=pending', assignments);
    return page;
  }
  const badge = (page: PageHarness<ReminderBellComponent>) => page.element.querySelector('.mat-badge-content');

  it('counts only the assignments that are due soon or overdue', () => {
    const page = render([overdue, tomorrow, later]);
    expect(badge(page)?.textContent).toBe('2');
    expect(page.get('bell').getAttribute('aria-label')).toBe('Reminders: 2 assignments');
  });

  it('changes as soon as a page shows one completed, without a request', () => {
    const page = render([overdue, tomorrow]);
    TestBed.inject(RemindersService).show([tomorrow]);
    page.fixture.detectChanges();
    expect(badge(page)?.textContent).toBe('1');
    page.expectNoRequests();
  });

  it('lists them, each linking to its place on the Assignments page', () => {
    const page = render([overdue]);
    page.click('bell');
    const link = document.querySelector('a[data-testid="reminder"]')!;
    expect(link.textContent?.replace(/\s+/g, ' ')).toMatch(/Lab record.*Overdue.*Sun 18 Oct/);
    expect(link.getAttribute('href')).toBe('/assignments#a3');
  });

  it('stays quiet when nothing is urgent or the request fails', () => {
    const page = new PageHarness(ReminderBellComponent);
    page.reply('GET', '/assignments?status=pending', null, 500);
    expect(page.get('bell').getAttribute('aria-label')).toBe('Reminders: none');
    expect(page.messages).toEqual([]);
  });
});
