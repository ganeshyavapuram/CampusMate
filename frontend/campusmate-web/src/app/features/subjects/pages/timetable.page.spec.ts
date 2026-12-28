import { ClassSlot } from '../../../shared/models/timetable.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { TimetablePage } from './timetable.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: false, exam_date: null };
const monday: ClassSlot = {
  id: 'c1',
  subject_id: 's1',
  subject_name: 'DBMS',
  weekday: 0,
  start_time: '09:00',
  end_time: '10:00',
};

describe('TimetablePage', () => {
  function reload(page: PageHarness<TimetablePage>, slots: ClassSlot[], subjects = [dbms]): void {
    page.reply('GET', '/subjects', subjects);
    page.reply('GET', '/timetable', slots);
  }

  function render(slots: ClassSlot[], subjects = [dbms]): PageHarness<TimetablePage> {
    const page = new PageHarness(TimetablePage);
    reload(page, slots, subjects);
    return page;
  }

  function pick(page: PageHarness<TimetablePage>, select: string, option: string): void {
    page.get(select).querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
    page.fixture.detectChanges();
    [...document.querySelectorAll<HTMLElement>('mat-option')].find((o) => o.textContent?.includes(option))!.click();
    page.fixture.detectChanges();
  }

  it('shows each class under its day', () => {
    const page = render([monday, { ...monday, id: 'c2', weekday: 6, start_time: '18:00', end_time: '19:30' }]);
    const days = page.all('day').map((day) => day.textContent?.replace(/\s+/g, ' '));
    expect(days.length).toBe(7);
    expect(days[0]).toMatch(/Monday.*DBMS.*09:00 – 10:00/);
    expect(days[1]).toMatch(/Tuesday.*No classes/);
    expect(days[6]).toMatch(/Sunday.*18:00 – 19:30/);
  });

  it('adds a class, which appears without a page reload', () => {
    const page = render([]);
    pick(page, 'subject-select', 'DBMS');
    pick(page, 'day-select', 'Monday');
    page.type('start-input', '09:00');
    page.type('end-input', '10:00');
    page.submit('slot-form');
    expect(page.reply('POST', '/timetable', monday, 201).request.body).toEqual({
      subject_id: 's1',
      weekday: 0,
      start_time: '09:00',
      end_time: '10:00',
    });
    reload(page, [monday]);
    expect(page.all('slot').length).toBe(1);
  });

  it("shows the server's message for an overlapping class", () => {
    const page = render([monday]);
    page.click('edit');
    page.type('end-input', '11:00');
    page.submit('slot-form');
    page.reply('PATCH', '/timetable/c1', { detail: 'This overlaps DBMS, 10:30 to 11:30.' }, 409);
    expect(page.text('form-error')).toBe('This overlaps DBMS, 10:30 to 11:30.');
  });

  it('sends nothing while a field is missing', () => {
    const page = render([]);
    page.submit('slot-form');
    expect(page.text()).toContain('Choose a subject.');
    expect(page.text()).toContain('Choose a start time.');
    page.expectNoRequests();
  });

  it('deletes only after confirming', () => {
    const page = render([monday]);
    page.dialogResult = false;
    page.click('delete');
    page.expectNoRequests();
    page.dialogResult = true;
    page.click('delete');
    page.reply('DELETE', '/timetable/c1', null, 204);
    reload(page, []);
    expect(page.all('slot').length).toBe(0);
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([], []).text('no-subjects')).toContain('Add your first subject');
  });
});
