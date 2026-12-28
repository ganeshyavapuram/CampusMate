import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { PageHarness } from '../../../shared/testing/page-harness';
import { NoteDetail, QuizHistory } from '../models/note.model';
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
  function render(
    loaded: NoteDetail,
    inputs: Record<string, unknown> = {},
    history: QuizHistory = { attempts: [], best: null },
  ): PageHarness<NotePage> {
    const page = new PageHarness(NotePage, { inputs: { id: 'n1', ...inputs } });
    page.reply('GET', '/notes/n1', loaded);
    page.reply('GET', '/notes/n1/quiz/attempts', history);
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

  it('lists past scores as the back end sorts them, with the best one on top', () => {
    const attempt = (id: string, score: number, taken_at: string) => ({ id, score, total: 8, taken_at });
    const newest = attempt('t2', 5, '2026-10-20T09:00:00Z');
    const best = attempt('t1', 7, '2026-10-19T09:00:00Z');
    const page = render(note, {}, { attempts: [newest, best], best });
    expect(page.text('best')).toBe('Best score: 7 / 8');
    expect(page.all('attempt').map((a) => a.querySelector('span')?.textContent)).toEqual(['5 / 8', '7 / 8']);
    expect(page.text('attempt')).toContain('20 Oct 2026');
  });

  it('says when there are no attempts', () => {
    expect(render(note).text('no-attempts')).toBe('No attempts yet');
  });

  it('keeps the old summary when regenerating it fails, and Retry regenerates again', () => {
    const page = render(note);
    page.click('regenerate-summary');
    page.reply('POST', '/notes/n1/summary/regenerate', { detail: 'The AI service is unavailable right now.' }, 503);
    expect(page.text('summary')).toContain('An inner join');
    expect(page.text('summary-error')).toContain('unavailable');
    page.click('retry-summary');
    page.reply('POST', '/notes/n1/summary/regenerate', { ...note, summary: '- New point.' });
    expect(page.text('summary')).toBe('New point.');
  });

  it('regenerates the quiz and says when it is ready or has failed', () => {
    const page = render(note);
    page.click('regenerate-quiz');
    expect(page.text('ai-progress')).toContain('Writing a new quiz');
    page.reply('POST', '/notes/n1/quiz/regenerate', null, 500);
    expect(page.text('quiz-error')).toContain("Couldn't write a new quiz");
    page.click('regenerate-quiz');
    page.reply('POST', '/notes/n1/quiz/regenerate', []);
    expect(page.messages).toEqual(['Your new quiz is ready.']);
  });

  it('shows the new title after a rename', () => {
    const page = render(note);
    page.dialogResult = { ...note, title: 'SQL joins' };
    page.click('rename');
    expect(page.text('title')).toBe('SQL joins');
  });

  it('goes back to the list after deleting', () => {
    const page = render(note);
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    page.click('delete');
    page.reply('DELETE', '/notes/n1', null, 204);
    expect(navigate).toHaveBeenCalledWith(['/notes']);
  });
});
