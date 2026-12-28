import { addDays, dateKey, mondayOf } from './dates';

describe('dates', () => {
  it('finds the Monday of a week, also from a Sunday and across a year', () => {
    expect(dateKey(mondayOf(new Date(2026, 9, 19)))).toBe('2026-10-19');
    expect(dateKey(mondayOf(new Date(2026, 9, 25, 23, 59)))).toBe('2026-10-19');
    expect(dateKey(mondayOf(new Date(2027, 0, 1)))).toBe('2026-12-28');
  });

  it('adds days across months', () => {
    expect(dateKey(addDays(new Date(2026, 9, 31), 1))).toBe('2026-11-01');
    expect(dateKey(addDays(new Date(2026, 9, 1), -1))).toBe('2026-09-30');
  });
});
