export interface Note {
  id: string;
  subject_id: string;
  subject_name: string;
  title: string;
  uploaded_at: string;
}

export interface NoteDetail extends Note {
  /** Null until the AI has written it. */
  summary: string | null;
  /** The note is long, so the AI read only the first part. */
  is_shortened: boolean;
}

/** A question as it is before the quiz is submitted: without its answer. */
export interface QuizQuestion {
  question: string;
  options: string[];
}

export interface QuizAttempt {
  id: string;
  score: number;
  total: number;
  taken_at: string;
}

export interface QuizResult extends QuizAttempt {
  /** The right option of each question, 0 to 3. */
  correct_answers: number[];
  new_badges: string[];
}

export interface QuizHistory {
  /** Newest first. */
  attempts: QuizAttempt[];
  best: QuizAttempt | null;
}
