import { CompletionReward } from '../../../shared/models/reward.model';

/** An assignment as the back end returns it. due_date is a calendar date, "YYYY-MM-DD". */
export interface Assignment {
  id: string;
  subject_id: string;
  subject_name: string;
  title: string;
  description: string | null;
  due_date: string;
  status: 'pending' | 'completed';
  /** Pending and due today or tomorrow, on the student's own calendar. */
  is_due_soon: boolean;
  /** Pending and due before today. */
  is_overdue: boolean;
  completed_at: string | null;
}

export interface CompletedAssignment extends Assignment {
  reward: CompletionReward;
}

/** Body for adding or editing an assignment. */
export interface AssignmentInput {
  title: string;
  subject_id: string;
  due_date: string;
  description: string | null;
}
