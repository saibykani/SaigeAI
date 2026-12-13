export interface User {
  id: string;
  email: string;
  name: string;
  roles: string[];
  auth_providers: string[];
  role?: UserRole;
  is_super_admin?: boolean;
  discoverable?: boolean;
  is_guest?: boolean;
}

export type UserRole = "jobseeker" | "recruiter" | "admin";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface PersonalInfo {
  name: string | null;
  email: string | null;
  phone: string | null;
  current_location: string | null;
  country: string | null;
  current_company: string | null;
  current_designation: string | null;
  total_experience_years: number | null;
  current_ctc: number | null;
  expected_ctc: number | null;
  ctc_currency: string | null;
  notice_period_days: number | null;
  availability: string | null;
  linkedin_url: string | null;
  naukri_url: string | null;
  github_url: string | null;
  portfolio_url: string | null;
}

export const SKILL_CATEGORIES = [
  ["primary", "Primary Skills"],
  ["secondary", "Secondary Skills"],
  ["programming_languages", "Programming Languages"],
  ["automation", "Automation"],
  ["frameworks", "Frameworks"],
  ["api_testing", "API Testing"],
  ["performance_testing", "Performance Testing"],
  ["manual_testing", "Manual Testing"],
  ["testing_tools", "Testing Tools"],
  ["tools", "Tools"],
  ["ci_cd", "CI/CD"],
  ["cloud", "Cloud"],
  ["databases", "Databases"],
] as const;

export type SkillCategory = (typeof SKILL_CATEGORIES)[number][0];
export type Skills = Record<SkillCategory, string[]>;

export interface Preferences {
  target_roles: string[];
  excluded_title_words?: string[];
  target_industries: string[];
  target_companies: string[];
  excluded_companies: string[];
  preferred_locations: string[];
  excluded_locations: string[];
  remote_preference: boolean | null;
  hybrid_preference: boolean | null;
  relocation: boolean | null;
  min_salary: number | null;
  max_salary: number | null;
  salary_currency: string | null;
  employment_types: string[];
  visa_requirement: string | null;
  timezone: string;
}

export interface Experience {
  company: string;
  title: string;
  location: string | null;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
  domain: string | null;
  responsibilities: string[];
  achievements: string[];
  technologies: string[];
}

export interface Project {
  name: string;
  description: string | null;
  role: string | null;
  technologies: string[];
  highlights: string[];
  url: string | null;
}

export interface Education {
  institution: string | null;
  degree: string;
  field: string | null;
  start_year: number | null;
  end_year: number | null;
  grade: string | null;
}

export interface Certification {
  name: string;
  issuer: string | null;
  issued: string | null;
  expires: string | null;
  credential_url: string | null;
}

export interface KnowledgeBase {
  professional_summary: string | null;
  domains: string[];
  experience: Experience[];
  projects: Project[];
  education: Education[];
  certifications: Certification[];
}

export interface Profile {
  personal: PersonalInfo;
  skills: Skills;
  preferences: Preferences;
  knowledge: KnowledgeBase;
  completeness: number;
  unknown_fields: string[];
  updated_at: string | null;
}

export interface ParsedExperience {
  company: string | null;
  title: string | null;
  location: string | null;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
  responsibilities: string[];
  achievements: string[];
  technologies: string[];
}

export interface ParsedResume {
  name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  links: { linkedin: string | null; github: string | null; portfolio: string | null; other: string[] };
  summary: string | null;
  skills: string[];
  tools: string[];
  experience: ParsedExperience[];
  projects: { name: string; highlights: string[]; technologies: string[] }[];
  education: {
    degree: string | null;
    institution: string | null;
    field: string | null;
    start_year: number | null;
    end_year: number | null;
    raw: string;
  }[];
  certifications: string[];
  achievements: string[];
  sections_found: string[];
  warnings: string[];
}

export interface Resume {
  id: string;
  name: string;
  kind: string;
  status: "active" | "archived";
  filename: string | null;
  content_type: string | null;
  size: number | null;
  current_version_id: string | null;
  version_count: number;
  job_id?: string | null;
  base_resume_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ResumeVersion {
  id: string;
  resume_id: string;
  version: number;
  base_resume_id: string | null;
  job_id: string | null;
  source: string;
  changes: string[];
  parsed: ParsedResume;
  raw_text: string;
  created_at: string;
}

export interface ResumeDetail extends Resume {
  current_version: ResumeVersion | null;
}

export interface ResumeCompare {
  a_version_id: string;
  b_version_id: string;
  skills_added: string[];
  skills_removed: string[];
  summary_changed: boolean;
  experience_count: [number, number];
  projects_count: [number, number];
  certifications_added: string[];
  certifications_removed: string[];
}

export interface ImportResult {
  applied: string[];
  skipped: string[];
  completeness: number;
}

export interface Dashboard {
  today: Record<
    | "jobs_found"
    | "relevant_jobs"
    | "applications_ready"
    | "applications_submitted"
    | "recruiters_contacted"
    | "replies"
    | "interviews"
    | "rejections"
    | "offers",
    number
  >;
  totals: { jobs: number; applications: number; interviews: number; resumes: number; applications_sent?: number; strong_matches?: number };
  high_match_jobs: { id: string; title: string; company: string; score: number }[];
  action_required: {
    applications_need_approval: number;
    followups_due: number;
    upcoming_interviews: number;
    profile_changes_pending: number;
    unknown_profile_fields: number;
  };
  funnel: { stage: string; count: number }[];
  profile: { completeness: number; unknown_fields: string[] };
  automation: { mode: AutomationMode; paused_all: boolean };
  trend: Record<"jobs_found" | "relevant_jobs" | "applications_submitted" | "interviews" | "documents" | "profile_changes", number[]>;
  health: {
    active_applications: number;
    response_rate: number | null;
    interview_rate: number | null;
    offer_rate: number | null;
    avg_match: number | null;
    avg_ats: number | null;
    followups_due: number;
    tailored_resumes: number;
    cover_letters: number;
  };
  upcoming_interviews: { id: string; company: string | null; role: string | null; round: string | null; scheduled_at: string; meeting_url: string | null }[];
  activity: { id: string; label: string; action: string; at: string }[];
  skills_in_demand: { skill: string; pct: number; jobs: number; candidate_has: boolean }[];
}

export type AutomationMode = "conservative" | "balanced" | "autonomous";

export const CAPABILITIES = [
  ["job_discovery", "Job Discovery"],
  ["applications", "Applications"],
  ["emails", "Emails"],
  ["recruiter_outreach", "Recruiter Outreach"],
  ["profile_updates", "Profile Updates"],
  ["gmail_sync", "Gmail Sync"],
] as const;

export type Capability = (typeof CAPABILITIES)[number][0];

export interface ProfileSchedule {
  linkedin_enabled: boolean;
  naukri_enabled: boolean;
  refresh_time: string;
  days: number[];
  naukri_daily_freshness: boolean;
}

export interface SchedulerJobRun {
  id: string;
  job: string;
  label: string;
  run_date: string;
  trigger: "cron" | "manual";
  status: "running" | "succeeded" | "failed" | "skipped";
  result: Record<string, unknown>;
  applied?: number;
  waiting?: number;
  started_at: string | null;
  finished_at: string | null;
}

export interface SchedulerStatus {
  timezone: string;
  paused_all: boolean;
  profile_schedule: ProfileSchedule;
  jobs: {
    job: string;
    label: string;
    next_run: string | null;
    last_run: SchedulerJobRun | null;
  }[];
  naukri_streak: number;
}

export interface AutomationSettings {
  mode: AutomationMode;
  paused_all: boolean;
  pauses: Record<Capability, boolean>;
  schedules: {
    timezone: string;
    profile_optimization_window: string;
    job_discovery_time: string;
    followup_time: string;
    analytics_time: string;
    gmail_sync_minutes: number;
  };
  profile_schedule: ProfileSchedule;
  limits: {
    daily_application_limit: number;
    daily_email_limit: number;
    daily_recruiter_contact_limit: number;
    min_match_score: number;
  };
  auto_apply: AutoApplySettings;
  auto_reply: { enabled: boolean; talent_details: boolean; resume: boolean; next_step: boolean; job_details: boolean };
  followups: { enabled: boolean; days: number[] };
  blocked_companies: string[];
  outreach: { mode: "manual" | "auto"; send_replies: boolean; send_followups: boolean; cold_email_jobs: boolean; templates: Record<string, string> };
}

export interface AutoApplySettings {
  enabled: boolean;
  min_score: number;
  daily_max: number;
  scopes: JobScope[];
  include_walk_in: boolean;
  email_apply: boolean;
}

export interface ConnectedAccount {
  provider: string;
  connected: boolean;
  scopes: string[];
  status: string;
}

export interface AppNotification {
  id: string;
  kind: string;
  title: string;
  body: string;
  link: string | null;
  details?: { platform: string; field: string; before: string; after: string }[];
  read: boolean;
  created_at: string;
}

export const RESUME_KINDS = [
  "Master Resume",
  "SDET Resume",
  "QA Automation Resume",
  "Performance Testing Resume",
  "API Testing Resume",
  "Java Automation Resume",
  "Other",
];

export type JobStatus = "new" | "saved" | "shortlisted" | "archived" | "rejected";

export interface JobSummary {
  id: string;
  title: string;
  company: string;
  location: string | null;
  country: string | null;
  remote: boolean | null;
  source: string;
  sources: string[];
  salary_min: number | null;
  salary_max: number | null;
  currency: string | null;
  experience_required: string | null;
  status: JobStatus;
  score: number | null;
  classification: string | null;
  posted_date: string | null;
  created_at: string;
}

export interface MatchResult {
  overall: number;
  classification: string;
  breakdown: Record<string, number | null>;
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  experience_gap: string | null;
  issues: string[];
  weights: Record<string, number>;
  computed_at: string;
}

export interface JDAnalysis {
  skills: string[];
  required_skills: string[];
  preferred_skills: string[];
  requirements: string[];
  nice_to_have: string[];
  responsibilities: string[];
  experience_min: number | null;
  experience_max: number | null;
  seniority: string | null;
  employment_type: string | null;
  domains: string[];
  education: string[];
  notice_period_max_days: number | null;
  no_visa_sponsorship: boolean;
  extraction: string;
}

export interface JobDetail extends JobSummary {
  employment_type: string | null;
  description: string;
  requirements: string[];
  nice_to_have: string[];
  skills: string[];
  application_url: string | null;
  deadline: string | null;
  source_refs: { source: string; source_job_id: string | null; url: string | null; first_seen: string }[];
  analysis: JDAnalysis;
  match: MatchResult | null;
  updated_at: string;
  recommended_resume?: { id: string; name: string; kind: string; overlap: number; of: number } | null;
}

export interface JobSource {
  id: string;
  provider: "greenhouse" | "lever" | "ashby";
  board: string;
  company_name: string | null;
  last_synced_at: string | null;
  last_result: Record<string, number | string> | null;
}

export type MatchWeights = Record<
  "skills" | "experience" | "role" | "domain" | "location" | "salary" | "notice_period" | "education" | "work_authorization",
  number
>;

// ---------------- Phase 7: profile sync
export type SyncPlatform = "linkedin" | "naukri" | "resume";
export type ApprovalStatus = "AUTO_APPROVED" | "USER_APPROVAL_REQUIRED" | "USER_APPROVED" | "USER_REJECTED" | "FAILED";

export interface SkillTrend {
  skill: string;
  pct: number;
  jobs: number;
  candidate_has: boolean;
}

export interface ProfileChange {
  id: string;
  platform: SyncPlatform;
  field: string;
  before: string | string[] | number | null;
  after: string | string[] | number | null;
  reason: string;
  source_jobs: string[];
  ai_confidence: number;
  approval_status: ApprovalStatus;
  action: string;
  validation: { status: string; violations: { type: string; value: string; reason: string }[] };
  applied_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConsistencyCheck {
  field: string;
  master: string | number;
  values: Record<string, string | number>;
  consistent: boolean;
  mismatched: string[];
}

export interface PlatformSummary {
  completeness: number;
  missing_fields: string[];
  keyword_alignment: number;
  skills_to_add: string[];
  pending_changes: number;
}

export interface SyncOverview {
  jobs_analyzed: number;
  trends: SkillTrend[];
  linkedin: PlatformSummary;
  naukri: PlatformSummary;
  resume: { pending_changes: number };
  consistency: { score: number | null; checks: ConsistencyCheck[]; discrepancies: ConsistencyCheck[] };
  last_run: string | null;
}

export interface LinkedInSnapshot {
  profile_url: string | null;
  headline: string | null;
  about: string | null;
  current_title: string | null;
  skills: string[];
  experience: { title: string; company: string; description: string | null }[];
  education: string[];
  certifications: string[];
  featured_links: string[];
  open_to_work: { enabled: boolean; titles: string[]; locations: string[]; job_types: string[] };
}

export interface NaukriSnapshot {
  profile_url: string | null;
  headline: string | null;
  summary: string | null;
  key_skills: string[];
  current_designation: string | null;
  current_company: string | null;
  total_experience_years: number | null;
  employment: { title: string; company: string; description: string | null }[];
  education: string[];
  preferred_roles: string[];
  preferred_locations: string[];
  expected_salary: number | null;
  notice_period_days: number | null;
  resume_updated_on: string | null;
  profile_updated_on: string | null;
}

// ---------------- Phase 3: resume AI
export interface AtsReport {
  score: number;
  required_coverage: number;
  preferred_coverage: number;
  matched_keywords: string[];
  missing_required: string[];
  missing_preferred: string[];
  checks: { check: string; passed: boolean }[];
  word_count: number;
}

export interface CoverLetter {
  id: string;
  job_id: string;
  resume_id: string | null;
  text: string;
  validation: { status: string; violations: { type: string; value: string; reason: string }[] } | null;
  engine: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobDocuments {
  resumes: (Resume & { ats: AtsReport | null; engine: string | null })[];
  cover_letters: CoverLetter[];
}

// ---------------- Phase 4: applications & interviews
export type ApplicationStatus =
  | "DISCOVERED" | "SHORTLISTED" | "READY_TO_APPLY" | "APPROVAL_REQUIRED" | "APPLYING" | "APPLIED"
  | "APPLICATION_FAILED" | "RECRUITER_CONTACTED" | "RECRUITER_REPLIED" | "SCREENING" | "ASSESSMENT"
  | "INTERVIEW_SCHEDULED" | "INTERVIEW_COMPLETED" | "OFFER" | "REJECTED" | "WITHDRAWN" | "CLOSED";

export interface Application {
  id: string;
  job_id: string | null;
  company: string;
  role: string;
  source: string | null;
  application_url: string | null;
  match_score: number | null;
  resume_id: string | null;
  cover_letter_id: string | null;
  status: ApplicationStatus;
  applied_at: string | null;
  last_contact_at: string | null;
  next_followup_at: string | null;
  recruiter_id: string | null;
  interview_id: string | null;
  created_at: string;
  updated_at: string;
  auto?: boolean;
  apply_email?: string | null;
  applied_via?: string | null;
  walk_in?: WalkIn | null;
}

export interface ApplicationAnswer {
  id: string;
  question: string;
  answer: string | null;
  source: string | null;
  confidence: "HIGH" | "MEDIUM" | "LOW";
  status: "ANSWERED" | "REVIEW_REQUIRED" | "USER_PROVIDED";
  sensitive: boolean;
  note: string | null;
}

export interface Interview {
  id: string;
  application_id: string | null;
  company: string | null;
  role: string | null;
  round: string | null;
  scheduled_at: string;
  timezone: string | null;
  duration_minutes: number;
  meeting_url: string | null;
  interviewer: string | null;
  interview_type: string | null;
  status: "upcoming" | "completed" | "rescheduled" | "cancelled";
  notes: string | null;
  source: string;
  created_at: string;
}

export interface ApplicationDetail extends Application {
  events: { id: string; type: string; note: string | null; from: string | null; to: string | null; source: string; email_id: string | null; at: string }[];
  answers: ApplicationAnswer[];
  followups: { id: string; kind: string; sequence: number; status: string; due_at: string }[];
  interviews: Interview[];
}

// ---------------- Phase 5: email & integrations
export interface InboxEmail {
  id: string;
  gmail_id: string | null;
  sender: string;
  subject: string;
  snippet: string;
  received_at: string;
  category: string;
  confidence: number;
  extracted: {
    sender_name: string | null;
    sender_email: string;
    sender_domain: string;
    interview_at: string | null;
    timezone: string;
    meeting_url: string | null;
    deadline: string | null;
    interview_round: string | null;
  };
  application_id: string | null;
  action: string | null;
  source: string;
}

export interface Integrations {
  google: { connected: boolean; available: boolean };
  gmail: { connected: boolean; available: boolean; email: string | null; method: "oauth" | "app_password" | null; api_send?: boolean; drive?: boolean; status: string; error: string | null; last_sync_at: string | null;
    last_result?: { search?: Record<"mail" | "portals", { matched?: number; fetched?: number; mailbox?: string; fallback?: boolean } | undefined> } | null };
  whatsapp: { connected: boolean; enabled: boolean; phone: string | null; error: string | null; muted?: string[] };
  linkedin: { snapshot: boolean; mode: string };
  naukri: { snapshot: boolean; mode: string };
  ats_boards: { count: number };
  claude: { enabled: boolean; model: string | null };
}

// ---------------- Recruiters & outreach
export type ContactRole = "recruiter" | "hiring_manager" | "referral" | "alumni" | "other";
export type OutreachKind = "referral" | "cold" | "hiring_manager" | "employee_intro" | "linkedin_note" | "followup" | "thank_you" | "reply";
export type OutreachStatus = "draft" | "approved" | "sent" | "replied" | "bounced" | "no_response" | "unsubscribed" | "cancelled";

export interface RecruiterContact {
  id: string;
  name: string;
  company: string;
  email: string | null;
  phone?: string | null;
  linkedin_url: string | null;
  title: string | null;
  role: ContactRole;
  tags: string[];
  notes: string | null;
  source: "manual" | "csv" | "gmail" | "job" | "portal";
  unsubscribed: boolean;
  company_type?: CompanyType;
  company_type_custom?: boolean;
  last_contacted_at: string | null;
  created_at: string;
}

export type CompanyType = "service" | "product" | "startup" | "unknown";

export interface PagedContacts {
  items: RecruiterContact[];
  total: number;
  page: number;
  page_size: number;
}

export interface CompanyCount {
  company: string;
  contacts: number;
  company_type: CompanyType;
}

export interface EmailTemplate {
  id: string;
  name: string;
  channel?: "email" | "linkedin";
  subject: string;
  body: string;
  kind: "cold" | "referral" | "followup" | "thank_you" | "hiring_manager";
  attach_resume: boolean;
  builtin: boolean;
}

export interface BulkPreview {
  template_id: string;
  selected: number;
  eligible: number;
  send_now: number;
  queued: number;
  skipped: { contact_id: string; name: string; company: string; reason: string }[];
  skipped_count: number;
  paused: boolean;
  attach_resume: boolean;
  max_per_action: number;
  quota: { daily_limit: number; sent_today: number; remaining_today: number; per_company_weekly_cap: number; can_send_from_saige: boolean };
  previews: { contact_id: string; name: string; company: string; to: string; subject: string; body: string; send_now: boolean }[];
}

export interface BulkResult {
  sent: number;
  queued: number;
  failed: number;
  skipped_count: number;
}

export interface Outreach {
  attach_resume?: boolean;
  asks?: string[];
  id: string;
  contact_id: string;
  job_id: string | null;
  parent_id: string | null;
  kind: OutreachKind;
  status: OutreachStatus;
  subject: string;
  body: string;
  company: string | null;
  contact_name: string | null;
  channel_hint: "email" | "linkedin";
  validation: { status: string; violations: { type: string; value: string; reason: string }[] } | null;
  mailto: string | null;
  gmail_compose: string | null;
  linkedin_url: string | null;
  approved_at: string | null;
  sent_at: string | null;
  sent_via?: "gmail" | "manual" | null;
  replied_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OutreachStats {
  can_send_from_saige: boolean;
  contacts_by_source: Record<string, number>;
  sent_today: number;
  daily_limit: number;
  remaining_today: number;
  by_status: Partial<Record<OutreachStatus, number>>;
  contacts: number;
  reply_rate: number | null;
  queued_bulk?: number;
  followups_due: { followup_id: string; outreach_id: string; contact_id: string; contact_name: string | null; company: string | null; subject: string; sequence: number; due_at: string }[];
}

// ---------------- Analytics
export interface GroupMetrics {
  label: string;
  applications: number;
  sent: number;
  responses: number;
  interviews: number;
  offers: number;
  response_rate: number | null;
  interview_rate: number | null;
  offer_rate: number | null;
}

export interface Breakdowns {
  overall: Omit<GroupMetrics, "label">;
  by_source: GroupMetrics[];
  by_role_family: GroupMetrics[];
  by_resume: GroupMetrics[];
  by_match: GroupMetrics[];
  weekly: { week: string; applied: number; responses: number; interviews: number; offers: number }[];
  time_to_response: { bucket: string; count: number }[];
  outreach: { kind: OutreachKind; sent: number; replied: number; reply_rate: number | null }[];
}

export interface OutreachTemplate {
  kind: OutreachKind | `wa_${string}` | `sms_${string}`;
  channel: "email" | "linkedin" | "whatsapp" | "sms";
  wa_link?: string;
  sms_link?: string;
  name: string;
  audience: string;
  description: string;
  subject: string;
  body: string;
}

export interface DiscoverResult {
  source: string;
  source_job_id: string | null;
  title: string;
  company: string;
  location: string | null;
  remote: boolean | null;
  url: string | null;
  posted: string | null;
  description: string;
  salary_min?: number | null;
  salary_max?: number | null;
  score: number;
  classification: string;
  matched_skills: string[];
  missing_skills: string[];
  saved_job_id: string | null;
  id?: string;
  source_label?: string;
  scope?: JobScope;
  walk_in?: WalkIn | null;
  hr_emails?: string[];
  apply_by_email?: boolean;
  exp_min?: number | null;
  exp_max?: number | null;
  employment_type?: string | null;
  snippet?: string;
}

export type JobScope = "country" | "remote" | "abroad";
export interface WalkIn { date: string | null; time: string | null; venue: string | null }

export type FeedItem = Omit<DiscoverResult, "description" | "id" | "scope" | "source_label"> & { id: string; scope: JobScope; source_label: string };

export interface JobFeed {
  roles: string[];
  country: string | null;
  built_at: string | null;
  errors: Record<string, string>;
  counts: { all: number; country: number; remote: number; abroad: number; walk_in: number; alerts: number; careers: number; with_email: number };
  items: FeedItem[];
}

export interface HiringPortal {
  key: string;
  name: string;
  method: "api" | "alerts";
  region: string;
  url: string;
  alert_help?: string;
  state: "connected" | "receiving" | "waiting" | "needs_gmail" | "setup";
  jobs: number;
  profile_url: string | null;
  alerts_on: boolean;
}

export interface AtsScore {
  score: number;
  required_coverage: number;
  preferred_coverage: number;
  matched_keywords: string[];
  missing_required: string[];
  missing_preferred: string[];
  checks: { check: string; passed: boolean }[];
  word_count: number;
  job: string;
  resume: string;
  tips: string[];
}

export interface DiscoverResponse {
  query: string;
  location: string | null;
  providers: string[];
  errors: Record<string, string>;
  results: DiscoverResult[];
}

// ---------------------------------------------------------------- Career portals
export type CareerFit = "strong" | "good" | "stretch" | "low";

export interface CareerJob {
  id: string;
  fresh?: boolean;
  ai_score?: number | null;
  rating?: "up" | "down" | null;
  category?: "manual" | "automation" | "qa" | "other";
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  salary_lpa?: number | null;
  salary_text?: string | null;
  item_id: string;
  company_id: string;
  company: string;
  tiers: string[];
  provider: string;
  title: string;
  location: string | null;
  city: string | null;
  country: string | null;
  remote: boolean | null;
  scope: JobScope;
  url: string | null;
  careers_url: string;
  posted: string | null;
  employment_type: string | null;
  score: number;
  fit: CareerFit;
  fit_label: string;
  matched_skills: string[];
  missing_skills: string[];
  exp_min: number | null;
  exp_max: number | null;
  snippet: string;
  has_description: boolean;
  active: boolean;
  first_seen: string;
  last_seen: string;
  emailed_at: string | null;
  saved_job_id: string | null;
}

export interface CareerChange {
  kind: "add" | "gap" | "nice" | "experience" | "title" | "info" | "ok";
  title: string;
  text: string;
  items?: string[];
}

export interface CareerJobDetail extends CareerJob {
  description: string;
  breakdown: Record<string, number | null>;
  issues: string[];
  required_skills: string[];
  preferred_skills: string[];
  resume: { id: string; name: string; overlap: number; of: number } | null;
  resume_changes: CareerChange[];
}

export interface CareerFacet {
  value: string;
  label: string;
  count: number;
}

export interface CareerScan {
  roles: string[];
  country: string | null;
  status: "running" | "ok" | "partial" | "failed" | "needs_profile" | "interrupted";
  error?: string;
  started_at: string;
  finished_at?: string;
  found: number;
  new: number;
  closed: number;
  strong_new: number;
  errors?: number;
  duration_ms?: number;
  companies?: { id: string; name: string; status: "ok" | "error"; found: number; error?: string }[];
  watch?: { companies: number; found: number; new: number; closed: number; errors: number; finished_at: string; duration_ms: number };
}

export interface CareerJobsPage {
  items: CareerJob[];
  total: number;
  page: number;
  page_size: number;
  facets: { companies: CareerFacet[]; countries: CareerFacet[]; fits: CareerFacet[]; scopes: CareerFacet[]; categories?: CareerFacet[]; employment_types?: CareerFacet[] };
  counts?: { last_24h: number; salary_listed: number };
  scan: CareerScan | null;
}

export interface CareerSettings {
  enabled: boolean;
  email_digest: boolean;
  digest_to: string;
  time: string;
  min_score: number;
  roles: string[];
  tiers: string[];
  companies: string[];
  locations: string[];
  watch: boolean;
  watch_seconds: number;
  manual_testing: boolean;
  categories: string[];
  exp_years: number | null;
  min_salary_lpa: number | null;
  alert_hours: number;
  quiet_start: string;
  quiet_end: string;
}

export interface CareerPortal {
  id: string;
  name: string;
  provider: string;
  tiers: string[];
  api: boolean;
  careers_url: string;
  search_url: string;
  selected: boolean;
  open_jobs: number;
  role_links: { role: string; url: string }[];
}

export interface CareerPortals {
  tiers: Record<string, string>;
  companies: CareerPortal[];
  roles: string[];
  location: string;
  settings: CareerSettings;
}

// ------------------------------------------------------------------ ATS Studio

export type EligibilityStatus = "met" | "not_met" | "partial" | "unknown";

export interface JDAnalysisReport {
  title: string;
  company: string | null;
  role: { seniority: string | null; employment_type: string | null; work_mode: string | null; salary: string | null; domains: string[] };
  score: number;
  classification: string;
  breakdown: Record<string, number | null>;
  verdict: { key: "eligible" | "partial" | "not_yet"; label: string };
  eligibility: { label: string; status: EligibilityStatus; text: string }[];
  skills: { required: { name: string; have: boolean }[]; preferred: { name: string; have: boolean }[]; required_coverage: number | null };
  requirements: { text: string; status: EligibilityStatus; why: string; nice_to_have: boolean }[];
  responsibilities: string[];
  strengths: string[];
  gaps: string[];
  issues: string[];
  keywords_to_use: string[];
  summary: string;
  company_detected?: boolean;
}

export interface StudioAts {
  score: number;
  required_coverage: number;
  preferred_coverage: number;
  matched_keywords: string[];
  missing_required: string[];
  missing_preferred: string[];
  checks: { check: string; passed: boolean }[];
  word_count: number;
}

export interface StudioTemplates {
  templates: { id: string; name: string; description: string }[];
  formats: { id: string; name: string }[];
}

export interface StudioResumeRow {
  id: string;
  name: string;
  company: string | null;
  title: string | null;
  template: string | null;
  ats_score: number | null;
  created_at: string;
}

export interface StudioGenerated {
  id: string;
  name: string;
  company: string;
  title: string;
  template: string;
  engine: string;
  ats: StudioAts;
  changes: string[];
  improve: string[];
  verdict: { key: string; label: string };
  html: string;
  headline?: string | null;
  experience_years?: number | null;
  company_detected?: boolean;
}

export interface ApplyQuestion { key: string; label: string; type: "text" | "number" }

export type ApplyDraft =
  | (StudioGenerated & { status: "ready"; to: string; subject: string; body: string; emails_found: string[]; gmail: string | null })
  | { status: "needs_details"; questions: ApplyQuestion[]; emails_found: string[]; company: string; gmail: string | null };

// ------------------------------------------------------------------ Saige learning

export interface MlStatus {
  relevance: {
    trained: boolean; version: number | null; metrics: { accuracy: number; auc: number | null; folds: number; bootstrapped?: boolean } | null; samples: number | null;
    auto_labels: number; sources: Record<string, number>; features: number;
    trained_at: string | null; top_positive: [string, number][]; top_negative: [string, number][]; labels_since: number; retrain_every: number; min_samples: number;
  };
  job_type: { trained: boolean; samples: number; min_samples: number };
  labels: { total: number; liked: number; disliked: number; type_corrections: number };
  history: { trained_at: string; status: string; samples: number; trigger: string; version: number | null; accuracy: number | null; auc: number | null }[];
}

export interface MlTask { id: string; title: string; company: string; location: string | null; score: number; ai_score: number | null; category: string | null; url: string; why: string }
export interface MlTrainResult { status: "trained" | "needs_data"; samples: number; version?: number; message?: string; metrics?: { accuracy: number; auc: number | null } }

// ---------------------------------------------------------------- admin + recruiter side

export interface AdminOverview {
  kpis: Record<"total_users" | "jobseekers" | "recruiters" | "admins" | "new_today" | "new_7d" | "new_30d" | "active_24h" | "active_7d"
    | "resumes" | "applications" | "portfolios_published" | "agent_runs" | "agent_runs_30d" | "recruiter_jobs", number>;
  signups: { date: string; count: number }[];
  agent_usage: { name: string; count: number }[];
  action_usage: { name: string; count: number }[];
}

export interface AdminUser {
  id: string; email: string; name: string; role: UserRole; is_super_admin: boolean; is_active: boolean;
  created_at: string | null; last_active_at: string | null; resumes: number; applications: number;
}

export interface AdminActivity { id: string; at: string | null; email: string; action: string; entity: string | null }

export interface RecruiterJob {
  id: string; title: string; company: string; location: string; description: string; skills: string[]; status: string; created_at: string | null;
}

export interface TalentCandidate {
  id: string; name: string; role: string | null; years: number | null; location: string | null; skills: string[];
  portfolio_url: string | null; matched_skills: string[]; missing_skills: string[]; match: number | null;
}

export interface SentTalentRequest {
  id: string; candidate_id: string; candidate_name: string; job_title: string | null; status: "pending" | "accepted" | "declined";
  created_at: string | null; contact: { email: string | null; phone: string | null } | null;
}

export interface IncomingTalentRequest {
  id: string; recruiter_name: string | null; job_title: string | null; company: string | null; message: string;
  status: "pending" | "accepted" | "declined"; created_at: string | null;
}

export interface InsightGroup {
  label: string; applied: number; replied: number; interviews: number; offers: number; rejections: number; ghosted: number;
  reply_rate: number | null; interview_rate: number | null; median_response_days: number | null; last_activity: string | null;
  tip?: string; outreach_sent?: number; outreach_replied?: number;
}
export interface InsightPick { label: string; applied: number; reply_rate?: number; interview_rate?: number }
export interface CompanyInsights {
  days: number | null; min_sample: number; overall: InsightGroup; companies: InsightGroup[]; sources: InsightGroup[];
  best_source: InsightPick | null; worst_source: InsightPick | null; best_interview_source: InsightPick | null; enough_data: boolean;
}

export interface Announcement { id: string; title: string; message: string; level: "info" | "warning" | "success"; created_at: string | null; expires_at: string | null }

export interface TrackingGroup { key: string | number; sent: number; replies: number; bounced: number; interviews: number; rate: number | null; enough_data: boolean }
export interface EmailTrackingStats {
  sent: number; replied: number; bounced: number; reply_rate: number | null; median_reply_hours: number | null; min_sample: number;
  by_template: TrackingGroup[]; by_kind: TrackingGroup[]; by_domain: TrackingGroup[]; by_weekday: TrackingGroup[]; by_hour: TrackingGroup[]; timezone: string;
}
export interface SentEmail {
  id: string; kind: string; template_id: string | null; template_name: string | null; to_email: string; company: string | null; role: string | null;
  subject: string; thread_id: string | null; status: "sent" | "replied" | "bounced"; sent_at: string; replied_at: string | null;
  reply_email_id: string | null; reply_category: string | null; reply_snippet: string | null; gmail_url: string | null;
}
export interface SentEmailPage { items: SentEmail[]; total: number; page: number; page_size: number }

// ---------------- Interview War Room
export interface WarRoomListItem {
  interview_id: string;
  company: string | null;
  role: string | null;
  round: string | null;
  scheduled_at: string;
  meeting_url: string | null;
  checklist_done: number;
  checklist_total: number;
}
export interface WarRoomItem { id: string; text: string; done: boolean; custom: boolean }
export interface WarRoomChecklist { items: WarRoomItem[]; done: number; total: number }
export interface WarRoomStory { kind: "project" | "experience"; name: string; role: string | null; skills: string[]; line: string }
export interface WarRoomQuestion {
  text: string;
  kind: string;
  skill: string | null;
  story: { name: string | null; line: string };
}
export interface WarRoom {
  interview_id: string;
  company: string | null;
  role: string | null;
  round: string | null;
  scheduled_at: string;
  duration_minutes: number;
  interviewer: string | null;
  has_job: boolean;
  links: { join: string | null; ics: string };
  skills: string[];
  brush_up: string[];
  requirements: { text: string; evidence: string | null }[];
  questions: WarRoomQuestion[];
  stories: WarRoomStory[];
  stories_note: string | null;
  checklist: WarRoomChecklist;
}

// ---- Career Wrapped ----
export type WrappedPeriod = "all" | "month" | "week";
export interface WrappedCount { name: string; count: number }
export interface Wrapped {
  period: WrappedPeriod;
  empty: boolean;
  applications: number;
  replies: number;
  interviews: number;
  offers: number;
  reply_rate: number | null;
  busiest_day: { date: string; count: number } | null;
  longest_streak: number;
  top_skills: WrappedCount[];
  top_companies: WrappedCount[];
  resumes_generated: number;
  outreach_sent: number;
  span_days: number;
  personality: { label: string; rule: string };
  generated_at: string;
}

// Offer Compare (decision layer on saved offers, /api/offers/compare)
export type OfferFactor = "money" | "growth" | "work_life" | "commute" | "learning" | "user_set";
export interface OfferMeta {
  location: string; commute_minutes: number; wfh_days: number; notice_days: number; buyout_amount: number; benefits: string[];
  health_cover: number; learning_budget: number; growth_notes: string; esop_grant_value: number; esop_vesting_years: number;
  esop_cliff_months: number; growth_rating: number | null; learning_rating: number | null; user_rating: number | null; application_id: string | null;
}
export interface OfferDecisionRow {
  id: string; name: string; company: string; ctc: number; best_regime: "new" | "old"; monthly_in_hand: number; real_monthly_cash: number;
  year1_cash: number; year1_esop: number; year1_total: number; cash_4y: number; esop_4y: number; total_4y: number;
  commute_hours_month: number; wfh_days: number; commute_minutes: number; location: string; notice_days: number; buyout_amount: number;
  benefits: string[]; health_cover: number; learning_budget: number; growth_notes: string; application_id: string | null;
  breakdown: Record<OfferFactor, { score: number; weight_pct: number; contribution: number }>; unrated: OfferFactor[]; score: number;
}
export interface OfferDecision {
  offers: OfferDecisionRow[]; weights: Record<OfferFactor, number>; winner: number | null; factors: OfferFactor[]; years: number; esop_note: string;
}

export interface RadarJob {
  id: string; origin: "feed" | "careers"; title: string; company: string; location: string | null; source: string; url: string;
  score: number; ai_score: number | null; fit: CareerFit; classification: string | null; scope: string | null;
  matched_skills: string[]; missing_skills: string[]; reasons: string[]; posted: string | null;
}
export interface RadarResponse { generated_from: { feed: number; careers: number }; total: number; items: RadarJob[] }
export interface RadarDigestResult { sent: number; to?: string; notified?: number; reason?: string; skipped?: string; error?: string }

// ---------------------------------------------------------------- ATS Studio v2, apply preview, model metrics
export interface BeforeAfterItem { kind: string; text: string; items?: string[] }
export interface BeforeAfter { before: number | null; after: number; delta: number | null; required_before?: number; required_after?: number; items: BeforeAfterItem[] }
export interface ChecklistSkill { skill: string; kind: "required" | "preferred"; confirmed: boolean }
export interface KeywordMapRow { keyword: string; required: boolean; verified: boolean; on_resume: boolean; mirrored: boolean }
export interface StudioInsightsData { before_after?: BeforeAfter | null; skill_checklist?: ChecklistSkill[]; keyword_map?: KeywordMapRow[]; section_order?: string[] }
export interface BulletFlag { code: string; message: string }
export interface BulletCheck { original: string; flags: BulletFlag[]; score: number; rewrite: string | null; ask: { field: string; prompt: string } | null; where?: string }
export interface RecruiterView {
  seen_first: { name: string | null; headline: string | null; contact: string[]; summary_start: string | null; latest_role: string | null; top_skills: string[] };
  top_third_sections: string[]; top_third_coverage: number | null;
  heatmap: { keyword: string; counts: Record<"summary" | "skills" | "experience" | "projects", number>; total: number; in_top_third: boolean }[];
  one_page: { estimated_lines: number; pages: number; fits: boolean; hint: string | null };
}
export interface CoverageChip { keyword: string; required: boolean; state: "on_resume" | "can_add" | "needs_confirmation" }
export interface ResumeVersionRow {
  id: string; name: string; company: string | null; title: string | null; template: string | null; created_at: string; ats_score: number | null;
  sent: number; replies: number; interviews: number; reply_rate: number | null;
}
export interface VersionDiff {
  a: ResumeVersionRow & { ats_score: number | null }; b: ResumeVersionRow & { ats_score: number | null };
  diff: { summary: { a: string | null; b: string | null; changed: boolean }; skills_added: string[]; skills_removed: string[]; bullets_added: string[]; bullets_removed: string[]; bullets_reordered: boolean };
}
export interface RecruiterReview {
  verdict: "shortlist" | "maybe" | "reject"; score: number; parts: Record<string, number>; top_fixes: { fix: string; points: number; how: string; kind: string }[];
  rewrites: { where: string; original: string; rewrite: string; ask: { prompt: string } | null; flags: string[] }[]; red_flags: string[]; note: string | null; engine: string;
}
export interface AutoImproveResult {
  before: number; after: number; reached_100: boolean; max_truthful_score: number; score_if_confirmed: number | null; saved: boolean; message: string; applied: string[];
  rounds: { round: number; score: number; applied: string[]; gain?: number; stopped?: string }[];
  blockers: { missing_skills: { skill: string; kind: "required" | "preferred" }[]; failed_checks: string[] };
}
export interface ApplyPreview {
  id: string; company?: string; role?: string; to?: string; subject?: string; body?: string; variant?: string; variant_reason?: string; error?: string;
  variants?: { id: string; name: string; subject: string }[]; diff?: { op: "add" | "del" | "same"; text: string }[];
  resume?: { id: string | null; name: string | null; tailored: boolean; will_tailor: boolean; ats_score: number | null };
  company_guard?: { blocked: boolean; last_sent: string | null; days: number };
  template_stats?: { key: string; sent: number; replies: number; rate: number | null; enough_data: boolean }[];
}
export interface MlModelMetrics { accuracy: number; auc: number | null; folds: number; brier?: number; brier_calibrated?: number; calibration?: [number, number]; n?: number }
export interface MlHistoryEntry { version: number; trained_at: string | null; trigger: string; samples: number; metrics: MlModelMetrics; score: number | null; promoted: boolean }
export interface SuggestionV2 { id: string; area: string; priority: number; title: string; why: string; link: string; items: string[]; impact: number; explain: string }
