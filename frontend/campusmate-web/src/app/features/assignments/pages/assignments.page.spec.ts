import { PageHarness } from '../../../shared/testing/page-harness';
import { Assignment } from '../models/assignment.model';
import { AssignmentsPage } from './assignments.page';

const pending: Assignment = {
  id: 'a1',
  subject_id: 's1',
  subject_name: 'DBMS',
  title: 'ER diagram',
  description: 'Chapter 3',
  due_date: '2099-01-15',
  status: 'pending',
  completed_at: null,
};
const completed: Assignment = { ...pending, id: 'a2', title: 'Essay', description: null, status: 'completed' };

describe('AssignmentsPage', () => {
  function render(assignments: Assignment[]): PageHarness<AssignmentsPage> {
    const page = new PageHarness(AssignmentsPage);
    page.reply('GET', '/assignments', assignments);
    return page;
  }

  it('lists the title, subject, due date and status of each assignment', () => {
    const page = render([pending, completed]);
    const rows = page.all('assignment').map((row) => row.textContent?.replace(/\s+/g, ' '));
    expect(rows[0]).toMatch(/ER diagram.*Pending.*DBMS · Due Thu 15 Jan 2099.*Chapter 3/);
    expect(rows[1]).toMatch(/Essay.*Completed/);
  });

  it('says so when there are none', () => {
    expect(render([]).text('empty')).toBe('No assignments yet');
  });

  it('offers to try again after a failure', () => {
    const page = new PageHarness(AssignmentsPage);
    page.reply('GET', '/assignments', null, 0);
    expect(page.text('load-error')).toContain("Can't reach CampusMate");
    page.click('retry');
    page.reply('GET', '/assignments', [pending]);
    expect(page.all('assignment').length).toBe(1);
  });
});
