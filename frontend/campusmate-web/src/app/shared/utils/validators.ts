import { AbstractControl, ValidationErrors, ValidatorFn } from '@angular/forms';

import { localToday } from './dates';

/** Text that may not be empty or longer than `max` once surrounding spaces are removed. */
export function requiredText(max: number): ValidatorFn {
  return ({ value }: AbstractControl<string>): ValidationErrors | null => {
    const text = (value ?? '').trim();
    if (!text) return { required: true };
    return text.length > max ? { tooLong: true } : null;
  };
}

/**
 * A date of today or later. `saved` gives the date the record already has: an old date may stay as it is while
 * other fields are edited, as the back end allows.
 */
export function notInPast(saved: () => string | null | undefined): ValidatorFn {
  return ({ value }: AbstractControl<string>): ValidationErrors | null =>
    !value || value >= localToday() || value === saved() ? null : { pastDate: true };
}

/** Daily study hours: 0.5 to 12, in steps of 0.5 (US-011). */
export function studyHours({ value }: AbstractControl<number | null>): ValidationErrors | null {
  if (value === null) return { required: true };
  return value >= 0.5 && value <= 12 && value * 2 === Math.round(value * 2) ? null : { studyHours: true };
}
