const BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => request<{ status: string; db_exists: boolean }>('/health'),

  overview: () => request<import('../types').OverviewStats>('/overview'),

  customers: (params: Record<string, string>) => {
    const qs = new URLSearchParams(params).toString();
    return request<import('../types').PaginatedResponse<import('../types').Lead>>(
      `/customers?${qs}`
    );
  },

  customerDetail: (id: string) =>
    request<import('../types').LeadDetail>(`/customers/${id}`),

  lifecycle: (stage?: string) => {
    const qs = stage ? `?stage=${encodeURIComponent(stage)}` : '';
    return request<{
      stages: import('../types').LifecycleStage[];
      stage_customers: import('../types').Lead[];
    }>(`/lifecycle${qs}`);
  },

  runPipeline: (refDate: string, incremental: boolean) =>
    request<import('../types').PipelineRun>('/pipeline/run', {
      method: 'POST',
      body: JSON.stringify({ ref_date: refDate, incremental }),
    }),

  pipelineStatus: () =>
    request<{ db_exists: boolean; last_run: import('../types').PipelineRun | null; total_runs: number }>(
      '/pipeline/status'
    ),

  dataQuality: (params?: Record<string, string>) => {
    const qs = params ? `?${new URLSearchParams(params).toString()}` : '';
    return request<{
      rejects: import('../types').RejectRecord[];
      summary: { source_table: string; count: number }[];
      reasons: { reject_reason: string; count: number }[];
      total: number;
    }>(`/data-quality${qs}`);
  },

  runs: () => request<{ runs: import('../types').PipelineRun[] }>('/runs'),

  runDetail: (id: string) => request<import('../types').PipelineRun>(`/runs/${id}`),
};
