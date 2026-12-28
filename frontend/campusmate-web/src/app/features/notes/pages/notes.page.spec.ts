import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { PageHarness } from '../../../shared/testing/page-harness';
import { Note } from '../models/note.model';
import { NotesPage } from './notes.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: false, exam_date: null };
const note: Note = {
  id: 'n1',
  subject_id: 's1',
  subject_name: 'DBMS',
  title: 'Joins',
  uploaded_at: '2026-10-19T09:00:00Z',
};

describe('NotesPage', () => {
  function render(notes: Note[] = [], subjects = [dbms]): PageHarness<NotesPage> {
    const page = new PageHarness(NotesPage);
    page.reply('GET', '/subjects', subjects);
    page.reply('GET', '/notes', notes);
    return page;
  }

  function choose(page: PageHarness<NotesPage>, name: string, size = 100): File {
    const file = new File(['x'], name);
    Object.defineProperty(file, 'size', { value: size });
    const input = page.get<HTMLInputElement>('file-input');
    Object.defineProperty(input, 'files', { value: [file], configurable: true });
    input.dispatchEvent(new Event('change'));
    page.fixture.detectChanges();
    return file;
  }

  function chooseSubject(page: PageHarness<NotesPage>): void {
    page.get('subject-select').querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
    page.fixture.detectChanges();
    document.querySelector<HTMLElement>('mat-option')!.click();
    page.fixture.detectChanges();
  }

  it('states the allowed files and that an AI service reads the notes', () => {
    const page = render();
    expect(page.text()).toContain('PDF or text files, up to 10 MB');
    expect(page.text('ai-notice')).toBe('Your notes are processed by an external AI service.');
    expect(page.get<HTMLInputElement>('file-input').accept).toBe('.pdf,.txt');
  });

  it('uploads the file with its subject and opens the note, which gets its summary', () => {
    const page = render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    expect(page.text('empty')).toBe('No notes yet');
    chooseSubject(page);
    const file = choose(page, 'joins.pdf');
    expect(page.text('file-name')).toBe('joins.pdf');
    page.submit('upload-form');
    expect(page.get<HTMLButtonElement>('upload').disabled).toBe(true);
    const body = page.reply('POST', '/notes', note, 201).request.body as FormData;
    expect(body.get('subject_id')).toBe('s1');
    expect((body.get('file') as File).name).toBe(file.name);
    expect(navigate).toHaveBeenCalledWith(['/notes', 'n1'], { queryParams: { summarizeNow: 1 } });
  });

  it('lists each note with a link to it', () => {
    const page = render([note]);
    expect(page.text('note')).toMatch(/Joins.*DBMS · Uploaded 19 Oct 2026/);
    expect(page.get('note-link').getAttribute('href')).toBe('/n1'); // relative: the test's own page is at "/"
  });

  it.each([
    ['essay.docx', 100, 'not supported'],
    ['big.pdf', 10 * 1024 * 1024 + 1, 'The limit is 10 MB'],
    ['empty.txt', 0, 'empty'],
  ])('refuses %s before sending anything', (name, size, message) => {
    const page = render();
    chooseSubject(page);
    choose(page, name, size);
    page.submit('upload-form');
    expect(page.text('file-error')).toContain(message);
    page.expectNoRequests();
  });

  it('asks for a subject and a file', () => {
    const page = render();
    page.submit('upload-form');
    expect(page.text()).toContain('Choose a subject.');
    expect(page.text('file-error')).toBe('Choose a file.');
    page.expectNoRequests();
  });

  it("shows the server's message, for example for a scanned PDF", () => {
    const page = render();
    chooseSubject(page);
    choose(page, 'scan.pdf');
    page.submit('upload-form');
    page.reply('POST', '/notes', { detail: 'No text found. It may be a scanned document.' }, 422);
    expect(page.text('upload-error')).toContain('scanned document');
    expect(page.text('file-name')).toBe('scan.pdf');
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([], []).text('no-subjects')).toContain('Add your first subject');
  });

  describe('library', () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => vi.useRealTimers());

    it('searches once the student stops typing', () => {
      const page = render([note]);
      page.type('search', 'jo');
      vi.advanceTimersByTime(200);
      page.type('search', ' join ');
      vi.advanceTimersByTime(299);
      page.expectNoRequests();
      vi.advanceTimersByTime(1);
      page.reply('GET', '/notes?q=join', []);
      expect(page.text('empty')).toBe('No notes match');
    });

    it('filters by subject', () => {
      const page = render([note]);
      page.get('subject-filter').querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
      page.fixture.detectChanges();
      document.querySelectorAll<HTMLElement>('mat-option')[1].click();
      page.reply('GET', '/notes?subject_id=s1', [note]);
      expect(page.all('note').length).toBe(1);
    });

    it('deletes only after confirming', () => {
      const page = render([note]);
      page.dialogResult = false;
      page.click('delete');
      page.expectNoRequests();
      page.dialogResult = true;
      page.click('delete');
      page.reply('DELETE', '/notes/n1', null, 204);
      page.reply('GET', '/notes', []);
      expect(page.text('empty')).toBe('No notes yet');
    });

    it('shows the new title after a rename', () => {
      const page = render([note]);
      page.dialogResult = note;
      page.click('rename');
      page.reply('GET', '/notes', [{ ...note, title: 'SQL joins' }]);
      expect(page.text('note')).toContain('SQL joins');
    });
  });
});
