-- Build queue support for the hourly build task
alter table business_builder.orders add column if not exists meta jsonb not null default '{}'::jsonb;

create or replace view business_builder.build_queue as
select o.id, o.status, o.email, coalesce(l.first_name, split_part(o.customer_name, ' ', 1)) as first_name,
       o.stripe_session_id, o.access_token, o.livemode, o.created_at, o.studio_done_at, o.meta,
       l.answers, l.reveal, o.studio
from business_builder.orders o
left join business_builder.reveal_leads l on l.id = o.lead_id;

revoke all on business_builder.build_queue from anon, authenticated;
