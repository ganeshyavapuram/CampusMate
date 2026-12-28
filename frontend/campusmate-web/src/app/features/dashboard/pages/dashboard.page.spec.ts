import { PageHarness } from '../../../shared/testing/page-harness';
import { DashboardPage } from './dashboard.page';

const slot = { subject_id: 's1', weekday: 0 };

describe('DashboardPage', () => {
  it("lists today's classes in time order", () => {
    const page = new PageHarness(DashboardPage);
    page.reply('GET', '/timetable/today', [
      { ...slot, id: 'c1', subject_name: 'DBMS', start_time: '09:00', end_time: '10:00' },
      { ...slot, id: 'c2', subject_name: 'Java', start_time: '11:00', end_time: '12:00' },
    ]);
    expect(page.all('class').map((c) => c.querySelector('strong')?.textContent)).toEqual(['DBMS', 'Java']);
    expect(page.element.querySelectorAll('h2').length).toBe(5);
  });

  it('links to the timetable when there are no classes today', () => {
    const page = new PageHarness(DashboardPage);
    page.reply('GET', '/timetable/today', []);
    expect(page.get('no-classes').querySelector('a')?.getAttribute('href')).toBe('/timetable');
  });
});
