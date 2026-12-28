/** A weekly class. weekday: 0 = Monday to 6 = Sunday. Times are "HH:MM". */
export interface ClassSlot {
  id: string;
  subject_id: string;
  subject_name: string;
  weekday: number;
  start_time: string;
  end_time: string;
}

export const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
