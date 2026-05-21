export type Severity = "low" | "medium" | "high";
export type AnalysisStatus = "received" | "parsed" | "analyzed" | "failed";
export type ThumbnailStatus = "rendered" | "unavailable" | "failed";

export type ApiErrorDetail = {
  field: string;
  reason: string;
};

export type ApiError = {
  code: string;
  message: string;
  details: ApiErrorDetail[];
  retryable: boolean;
};

export type Meta = {
  request_id: string;
  timestamp: string;
};

export type Envelope<T> = {
  data: T | null;
  error: ApiError | null;
  meta: Meta;
};

export type BrandRule = {
  rule_key: string;
  title: string;
  category: string;
  description: string;
  severity: Severity;
};

export type Finding = {
  finding_id: string;
  rule_key: string;
  title: string;
  summary: string;
  severity: Severity;
  confidence: number;
  slide_number: number | null;
  evidence: string[];
  brand_rule: BrandRule;
};

export type SlideThumbnail = {
  status: ThumbnailStatus;
  content_type: string | null;
  width_px: number | null;
  height_px: number | null;
  data_url: string | null;
  error_code: string | null;
};

export type SlideAnalysis = {
  slide_number: number;
  title: string | null;
  text_fragments: string[];
  thumbnail: SlideThumbnail | null;
  notes_present: boolean;
  shape_count: number;
  table_count: number;
  findings: Finding[];
};

export type DeckAnalysis = {
  deck_id: string;
  original_filename: string;
  uploaded_at: string;
  file_size_bytes: number;
  slide_count: number;
  analysis_status: AnalysisStatus;
  slides: SlideAnalysis[];
  findings: Finding[];
};

export type ReviewDecisionValue = "accepted" | "rejected";

export type ReviewDecision = {
  findingId: string;
  decision: ReviewDecisionValue;
  reviewedAt: string;
};

export type ReviewDecisionMap = Record<string, ReviewDecision>;
