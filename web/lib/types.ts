export type Change = {
  id: number;
  bbox: { x: number; y: number; width: number; height: number };
  changed_pixels: number;
};

export type UploadResult = {
  run_id: string;
  supporting_count: number;
  original_preview: string;
  revised_preview: string;
};

export type ComparisonResult = {
  image_width: number;
  image_height: number;
  alignment_score: number;
  changes: Change[];
  overlay_url: string;
};

export type AnalysisResult = UploadResult & ComparisonResult;

export type QuestionAnswer = {
  answer: string;
  evidence: string[];
  uncertain: boolean;
};
