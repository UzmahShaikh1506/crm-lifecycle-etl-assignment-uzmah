export interface Lead {
  lead_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  company: string;
  company_size: number | null;
  industry: string;
  country: string;
  source: string;
  lead_status: string;
  created_date: string;
  owner: string;
  lead_score: number;
  lifecycle_stage: string;
  team: string;
  priority: string;
  route_reason: string;
}

export interface LeadDetail extends Lead {
  activities: Activity[];
  opportunities: Opportunity[];
  orders: Order[];
  tickets: Ticket[];
  stage_history: StageSnapshot[];
}

export interface Activity {
  activity_id: string;
  lead_id: string;
  activity_type: string;
  activity_date: string;
}

export interface Opportunity {
  opp_id: string;
  lead_id: string;
  stage: string;
  amount: number;
  close_date: string;
}

export interface Order {
  order_id: string;
  lead_id: string;
  order_date: string;
  amount: number;
  contract_end_date: string;
}

export interface Ticket {
  ticket_id: string;
  lead_id: string;
  opened_date: string;
  status: string;
  severity: string;
}

export interface StageSnapshot {
  run_date: string;
  lead_id: string;
  lifecycle_stage: string;
  team: string;
  lead_score: number;
  priority: string;
}

export interface PipelineRun {
  run_id: string;
  timestamp: string;
  ref_date: string;
  incremental: boolean;
  status: string;
  duration_seconds: number;
  log?: string;
  clean_leads?: number;
  quarantined?: number;
  teams_served?: number;
  duplicates?: number;
  error?: string;
}

export interface RejectRecord {
  source_table: string;
  record_id: string;
  reject_reason: string;
  [key: string]: string;
}

export interface OverviewStats {
  total_customers: number;
  valid_records: number;
  rejected_records: number;
  total_activities: number;
  total_orders: number;
  total_opportunities: number;
  lifecycle_distribution: { lifecycle_stage: string; count: number }[];
  team_workload: { team: string; priority: string; count: number }[];
  runs: PipelineRun[];
  latest_run: PipelineRun | null;
}

export interface LifecycleStage {
  lifecycle_stage: string;
  team: string;
  priority: string;
  count: number;
  avg_score: number;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
  filters: {
    stages: string[];
    sources: string[];
    teams: string[];
  };
}
