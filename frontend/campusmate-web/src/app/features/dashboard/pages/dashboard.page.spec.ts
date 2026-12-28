import { PageHarness } from '../../../shared/testing/page-harness';
import { DashboardPage } from './dashboard.page';

describe('DashboardPage', () => {
  it('has a card for each section and a row for XP and streak', () => {
    const page = new PageHarness(DashboardPage);
    expect(page.element.querySelectorAll('h2').length).toBe(4);
    expect(page.text('stats')).toContain('XP');
    expect(page.text('stats')).toContain('Streak');
  });
});
