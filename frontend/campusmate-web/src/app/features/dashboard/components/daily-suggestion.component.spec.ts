import { PageHarness } from '../../../shared/testing/page-harness';
import { DailySuggestionComponent } from './daily-suggestion.component';

describe('DailySuggestionComponent', () => {
  it('shows the suggestion once it arrives', () => {
    const page = new PageHarness(DailySuggestionComponent);
    expect(page.text('suggestion')).toContain('Thinking of a suggestion');
    page.reply('GET', '/dashboard/suggestion', { text: 'Revise joins in DBMS today.' });
    expect(page.text('suggestion')).toContain('Revise joins in DBMS today.');
  });

  it.each([503, 429, 0])('shows a fixed message after error %s', (status) => {
    const page = new PageHarness(DailySuggestionComponent);
    page.reply('GET', '/dashboard/suggestion', null, status);
    expect(page.text('suggestion')).toContain('Suggestion unavailable');
    expect(page.messages).toEqual([]);
  });

  it('shows nothing when there is nothing to suggest', () => {
    const page = new PageHarness(DailySuggestionComponent);
    page.reply('GET', '/dashboard/suggestion', { text: null });
    expect(page.all('suggestion').length).toBe(0);
  });
});
