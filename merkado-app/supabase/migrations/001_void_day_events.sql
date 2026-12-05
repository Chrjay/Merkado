-- Migration 001: Support soft-voiding mis-clicked day_events (rainy, closed, stockout).
-- Safe to run on an existing live Supabase project via SQL Editor.

alter table public.day_events add column if not exists voided boolean not null default false;
alter table public.day_events add column if not exists voided_at timestamptz;

create or replace view reporting.v_day_events as
select d.event_date as "Date", d.event_time as "Time", d.type as "Type",
       case when d.type = 'stockout' then p.product end as "Product",
       case when d.type = 'stockout' then p.unit end as "Unit"
from public.day_events d
left join public.products p using (product_id)
where not d.voided;

-- Note: Also re-run the `create or replace function public.submit_events(...)` block
-- from supabase/schema.sql (or re-run all of supabase/schema.sql, which is idempotent).
