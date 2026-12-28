import { HttpErrorResponse } from '@angular/common/http';

import { apiErrorMessage } from './api-error';

describe('apiErrorMessage', () => {
  const fallback = 'Something went wrong.';

  it("shows the back end's own message", () => {
    const error = new HttpErrorResponse({ status: 409, error: { detail: 'You already have a subject called "DBMS".' } });
    expect(apiErrorMessage(error, fallback)).toBe('You already have a subject called "DBMS".');
  });

  it('uses the fallback for validation lists and other shapes', () => {
    const error = new HttpErrorResponse({ status: 422, error: { detail: [{ msg: 'too short' }] } });
    expect(apiErrorMessage(error, fallback)).toBe(fallback);
    expect(apiErrorMessage(new Error('x'), fallback)).toBe(fallback);
  });

  it('explains when the server cannot be reached', () => {
    expect(apiErrorMessage(new HttpErrorResponse({ status: 0 }), fallback)).toContain("Can't reach CampusMate");
  });
});
