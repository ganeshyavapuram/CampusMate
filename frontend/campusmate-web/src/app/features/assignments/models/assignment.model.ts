/** An assignment as the back end returns it. due_date is a calendar date, "YYYY-MM-DD". */
export interface Assignment {
  id: string;
  subject_id: string;
  subject_name: string;
  title: string;
  description: string | null;
  due_date: string;
  status: 'pending' | 'completed';
  completed_at: string | null;
}

/** Body for adding or editing an assignment. */
export interface AssignmentInput {
  title: string;
  subject_id: string;
  due_date: string;
  description: string | null;
}
