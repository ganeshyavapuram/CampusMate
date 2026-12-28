import { PageHarness } from '../../../shared/testing/page-harness';
import { QuizPage } from './quiz.page';

const questions = Array.from({ length: 8 }, (_, i) => ({
  question: `Question number ${i + 1}?`,
  options: ['A', 'B', 'C', 'D'].map((letter) => `${letter}${i + 1}`),
}));
const result = {
  id: 't1',
  score: 1,
  total: 8,
  taken_at: '2026-10-19T09:00:00Z',
  correct_answers: [1, 0, 0, 0, 0, 0, 0, 0],
  new_badges: [],
};

describe('QuizPage', () => {
  function render(): PageHarness<QuizPage> {
    const page = new PageHarness(QuizPage, { inputs: { id: 'n1' } });
    expect(page.text('ai-progress')).toContain('Getting your quiz ready');
    page.reply('POST', '/notes/n1/quiz', questions);
    return page;
  }

  function goToLast(page: PageHarness<QuizPage>): void {
    for (let i = 0; i < 7; i++) page.click('next');
  }

  it('shows one question at a time with its four options', () => {
    const page = render();
    expect(page.text('progress')).toBe('Question 1 of 8');
    expect(page.text('question')).toBe('Question number 1?');
    expect(page.all('option').map((o) => o.textContent?.trim())).toEqual(['A1', 'B1', 'C1', 'D1']);
    expect(page.get<HTMLButtonElement>('back').disabled).toBe(true);
    page.click('next');
    expect(page.text('question')).toBe('Question number 2?');
  });

  it('keeps an answer when the student goes back to it', () => {
    const page = render();
    page.click('option', 1);
    page.click('next');
    expect(page.element.querySelectorAll('input:checked').length).toBe(0);
    page.click('back');
    expect(page.get('option', 1).querySelector<HTMLInputElement>('input')!.checked).toBe(true);
  });

  it('asks before submitting with unanswered questions', () => {
    const page = render();
    page.click('option', 1);
    goToLast(page);
    page.dialogResult = false;
    page.click('submit');
    expect(JSON.stringify(page.dialogs)).toContain('7 questions are not answered and will count as wrong.');
    page.expectNoRequests();
  });

  it('shows the score and the right answer to every question after submitting', () => {
    const page = render();
    page.click('option', 1);
    page.click('next');
    page.click('option', 3);
    for (let i = 0; i < 6; i++) page.click('next');
    page.click('submit');
    const post = page.reply('POST', '/notes/n1/quiz/attempts', { ...result, new_badges: ['Perfect Score'] }, 201);
    expect(post.request.body).toEqual({ answers: [1, 3, null, null, null, null, null, null] });

    expect(page.text('score')).toBe('1 / 8 correct');
    const review = page.all('review').map((item) => item.textContent?.replace(/\s+/g, ' '));
    expect(review.length).toBe(8);
    expect(review[0]).toMatch(/Correct.*Correct answer: B1/);
    expect(review[1]).toMatch(/Wrong.*Your answer: D2.*Correct answer: A2/);
    expect(review[2]).toMatch(/Not answered.*Correct answer: A3/);
    expect(page.messages).toEqual(['Badge unlocked: Perfect Score!']);

    page.click('restart');
    expect(page.text('progress')).toBe('Question 1 of 8');
    expect(page.element.querySelectorAll('input:checked').length).toBe(0);
  });

  it('keeps the answers when submitting fails', () => {
    const page = render();
    goToLast(page);
    page.click('option', 2);
    page.click('submit');
    page.reply('POST', '/notes/n1/quiz/attempts', null, 500);
    expect(page.text('submit-error')).toContain('Your answers are still here.');
    expect(page.get('option', 2).querySelector<HTMLInputElement>('input')!.checked).toBe(true);
  });

  it('offers Retry when the AI cannot make the quiz', () => {
    const page = new PageHarness(QuizPage, { inputs: { id: 'n1' } });
    page.reply('POST', '/notes/n1/quiz', { detail: 'The AI service is unavailable right now.' }, 503);
    expect(page.text('quiz-error')).toBe('The AI service is unavailable right now.');
    page.click('retry');
    page.reply('POST', '/notes/n1/quiz', questions);
    expect(page.text('progress')).toBe('Question 1 of 8');
  });
});
