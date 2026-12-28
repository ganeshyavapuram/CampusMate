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
