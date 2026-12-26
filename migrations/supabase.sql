-- =============================================================================
-- PrivacyGuard AI - Optional Supabase PostgreSQL Migration
-- =============================================================================
-- Purpose: Stores ONLY sanitized, pseudonymous session summaries, structured
-- decision records, and aggregate metrics. Raw IPs, request bodies, headers,
-- authorization tokens, query strings, emails, and fingerprints are NEVER
-- stored in these tables.
--
-- Retention note: Application cleanup removes session-linked rows after
-- 15 minutes of inactivity or 60 minutes max lifetime. Cloud provider logs,
-- WAL archives, and automated database backups may retain snapshots under
-- separate provider retention policies.
-- =============================================================================

create table if not exists public.sessions (
    session_id text primary key check (session_id ~ '^pgs_[a-f0-9]{16,32}$'),
    created_at double precision not null,
    last_seen double precision not null,
    verified_integration boolean not null default false,
    auth_status text not null default 'none'
        check (auth_status in ('none', 'verified_integration', 'invalid_credential')),
    risk_level text not null default 'low'
        check (risk_level in ('low', 'medium', 'high')),
    current_action text not null default 'allow'
        check (current_action in ('allow', 'monitor', 'temp_rate_limit')),
    recovery_status text not null default 'normal'
        check (recovery_status in ('normal', 'restricted', 'expired_reassessing', 'recovered')),
    is_simulated boolean not null default false
);

create table if not exists public.behavior_summaries (
    session_id text primary key references public.sessions(session_id) on delete cascade,
    updated_at double precision not null,
    request_count integer not null default 0 check (request_count >= 0),
    allowed_count integer not null default 0 check (allowed_count >= 0),
    limited_count integer not null default 0 check (limited_count >= 0),
    error_count integer not null default 0 check (error_count >= 0),
    requests_per_window double precision not null default 0,
    mean_interval_s double precision not null default 0,
    std_interval_s double precision not null default 0,
    repeated_route_ratio double precision not null default 0
        check (repeated_route_ratio >= 0 and repeated_route_ratio <= 1),
    burst_count integer not null default 0 check (burst_count >= 0),
    error_rate double precision not null default 0
        check (error_rate >= 0 and error_rate <= 1),
    anomaly_score double precision not null default 0
        check (anomaly_score >= 0 and anomaly_score <= 1),
    detector_mode text not null default 'isolation_forest'
        check (detector_mode in ('isolation_forest', 'rules_only_fallback')),
    route_category_counts jsonb not null default '{}'::jsonb,
    restriction_expires_at double precision,
    post_expiry_ok_count integer not null default 0 check (post_expiry_ok_count >= 0)
);

create table if not exists public.decisions (
    decision_id text primary key,
    session_id text not null references public.sessions(session_id) on delete cascade,
    timestamp double precision not null,
    stage text not null,
    event_type text not null,
    risk_level text not null check (risk_level in ('low', 'medium', 'high')),
    action text not null check (action in ('allow', 'monitor', 'temp_rate_limit')),
    anomaly_score double precision not null default 0,
    detector_mode text not null default 'isolation_forest',
    reasons jsonb not null default '[]'::jsonb,
    evidence jsonb not null default '{}'::jsonb,
    verified_integration boolean not null default false,
    restriction_duration_s integer,
    restriction_expires_at double precision,
    http_status integer,
    outcome text not null default ''
);

create table if not exists public.aggregate_metrics (
    id bigserial primary key,
    timestamp double precision not null,
    total_requests integer not null default 0,
    allowed_requests integer not null default 0,
    limited_requests integer not null default 0,
    active_restrictions integer not null default 0,
    suspicious_sessions integer not null default 0
);

create index if not exists idx_sessions_last_seen on public.sessions(last_seen);
create index if not exists idx_decisions_session on public.decisions(session_id);
create index if not exists idx_decisions_timestamp on public.decisions(timestamp desc);
create index if not exists idx_aggregate_metrics_ts on public.aggregate_metrics(timestamp desc);

-- =============================================================================
-- Row Level Security (RLS) & Least-Privilege Grants
-- =============================================================================
-- Deny all public (anon) and unprivileged authenticated direct table access.
-- Only the PrivacyGuard backend using the server-side service_role key may
-- read, insert, update, or delete rows.

alter table public.sessions enable row level security;
alter table public.behavior_summaries enable row level security;
alter table public.decisions enable row level security;
alter table public.aggregate_metrics enable row level security;

revoke all on public.sessions from anon, authenticated;
revoke all on public.behavior_summaries from anon, authenticated;
revoke all on public.decisions from anon, authenticated;
revoke all on public.aggregate_metrics from anon, authenticated;

grant select, insert, update, delete on public.sessions to service_role;
grant select, insert, update, delete on public.behavior_summaries to service_role;
grant select, insert, update, delete on public.decisions to service_role;
grant select, insert, update, delete on public.aggregate_metrics to service_role;

drop policy if exists "service_role_all_sessions" on public.sessions;
create policy "service_role_all_sessions"
    on public.sessions for all
    to service_role
    using (true)
    with check (true);

drop policy if exists "service_role_all_summaries" on public.behavior_summaries;
create policy "service_role_all_summaries"
    on public.behavior_summaries for all
    to service_role
    using (true)
    with check (true);

drop policy if exists "service_role_all_decisions" on public.decisions;
create policy "service_role_all_decisions"
    on public.decisions for all
    to service_role
    using (true)
    with check (true);

drop policy if exists "service_role_all_metrics" on public.aggregate_metrics;
create policy "service_role_all_metrics"
    on public.aggregate_metrics for all
    to service_role
    using (true)
    with check (true);
