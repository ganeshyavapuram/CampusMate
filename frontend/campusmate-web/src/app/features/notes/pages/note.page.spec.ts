import { PageHarness } from '../../../shared/testing/page-harness';
import { NoteDetail } from '../models/note.model';
import { NotePage } from './note.page';

const note: NoteDetail = {
  id: 'n1',
  subject_id: 's1',
  subject_name: 'DBMS',
  title: 'Joins',
  uploaded_at: '2026-10-19T09:00:00Z',
  summary: '- An inner join keeps matching rows.\n- An outer join keeps all rows.',
  is_shortened: false,
};

describe('NotePage', () => {
  function render(loaded: NoteDetail, inputs: Record<string, unknown> = {}): PageHarness<NotePage> {
    const page = new PageHarness(NotePage, { inputs: { id: 'n1', ...inputs } });
    page.reply('GET', '/notes/n1', loaded);
    return page;
  }

  it('shows the saved summary as a list, without asking for a new one', () => {
    const page = render(note);
    expect(page.text('title')).toBe('Joins');
    const points = [...page.get('summary').querySelectorAll('li')].map((li) => li.textContent);
    expect(points).toEqual(['An inner join keeps matching rows.', 'An outer join keeps all rows.']);
    page.expectNoRequests();
  });

  it('says when the summary covers only the first part', () => {
    expect(render({ ...note, is_shortened: true }).text('shortened')).toContain('only its first part');
  });

  it('generates a summary, and offers Retry when the AI fails', () => {
    const page = render({ ...note, summary: null });
    page.click('generate-summary');
    expect(page.text('ai-progress')).toContain('writing a summary');
    page.reply('POST', '/notes/n1/summary', { detail: 'The AI service is unavailable right now.' }, 503);
    expect(page.text('summary-error')).toBe('The AI service is unavailable right now.');
    page.click('retry-summary');
    page.reply('POST', '/notes/n1/summary', note);
    expect(page.text('summary')).toContain('An inner join');
    expect(page.all('summary-error').length).toBe(0);
  });

  it('starts by itself right after an upload, but never when there is a summary', () => {
    render({ ...note, summary: null }, { summarizeNow: '1' }).reply('POST', '/notes/n1/summary', note);
  });

  it('does not ask again for a note that has its summary', () => {
    render(note, { summarizeNow: '1' }).expectNoRequests();
  });

  it("shows the server's message for a note that isn't there", () => {
    const page = new PageHarness(NotePage, { inputs: { id: 'n9' } });
    page.reply('GET', '/notes/n9', { detail: 'Note not found.' }, 404);
    expect(page.text('load-error')).toContain('Note not found.');
  });
});
