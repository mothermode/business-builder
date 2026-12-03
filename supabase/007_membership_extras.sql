-- Membership (A$27 a month) and extras (another product for the same business, A$79 or A$49 for members).

create table if not exists business_builder.memberships (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references business_builder.orders(id),
  stripe_session_id text unique,
  stripe_subscription_id text unique not null,
  stripe_customer_id text,
  email text,
  livemode boolean not null default false,
  status text not null default 'active',
  current_period_end timestamptz,
  cancel_at_period_end boolean not null default false,
  started_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists memberships_order on business_builder.memberships(order_id, started_at desc);

create table if not exists business_builder.member_drops (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references business_builder.orders(id),
  period text not null check (period ~ '^\d{4}-\d{2}$'),
  drop jsonb not null,
  created_at timestamptz not null default now(),
  delivered_at timestamptz,
  unique (order_id, period)
);

create table if not exists business_builder.extras (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references business_builder.orders(id),
  stripe_session_id text unique not null,
  livemode boolean not null default false,
  amount_aud_cents integer not null,
  member_price boolean not null default false,
  brief jsonb not null default '{}'::jsonb,
  status text not null default 'waiting',
  product_token uuid not null unique default gen_random_uuid(),
  build jsonb,
  meta jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  delivered_at timestamptz
);

alter table business_builder.memberships enable row level security;
alter table business_builder.member_drops enable row level security;
alter table business_builder.extras enable row level security;
revoke all on business_builder.memberships, business_builder.member_drops, business_builder.extras from anon, authenticated;

-- Latest membership for an order
create or replace function business_builder.latest_membership(p_order uuid) returns business_builder.memberships
language sql stable security definer set search_path to '' as $$
  select * from business_builder.memberships where order_id = p_order order by started_at desc limit 1
$$;
revoke all on function business_builder.latest_membership(uuid) from public, anon, authenticated;

create or replace function public.bb_member_join(p_token uuid, p_session_id text, p_sub text, p_customer text, p_email text,
  p_status text, p_period_end timestamptz, p_cancel boolean, p_livemode boolean) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders;
begin
  if p_session_id !~ '^cs_(test|live)_[A-Za-z0-9]{10,200}$' or p_sub !~ '^sub_[A-Za-z0-9]{8,100}$' then
    return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  insert into business_builder.memberships (order_id, stripe_session_id, stripe_subscription_id, stripe_customer_id, email, livemode, status, current_period_end, cancel_at_period_end)
  values (o.id, p_session_id, p_sub, left(p_customer, 100), lower(left(p_email, 200)), coalesce(p_livemode, false), left(coalesce(p_status, 'active'), 30), p_period_end, coalesce(p_cancel, false))
  on conflict (stripe_subscription_id) do update set status = excluded.status, current_period_end = excluded.current_period_end,
    cancel_at_period_end = excluded.cancel_at_period_end, updated_at = now()
  where business_builder.memberships.order_id = o.id;
  return jsonb_build_object('ok', true);
end; $$;

create or replace function public.bb_member_sub(p_token uuid) returns text
language sql stable security definer set search_path to '' as $$
  select m.stripe_subscription_id from business_builder.orders o
  join business_builder.memberships m on m.order_id = o.id
  where o.access_token = p_token order by m.started_at desc limit 1
$$;

create or replace function public.bb_member_set(p_token uuid, p_sub text, p_status text, p_period_end timestamptz, p_cancel boolean) returns boolean
language plpgsql security definer set search_path to '' as $$
begin
  update business_builder.memberships m set status = left(p_status, 30), current_period_end = p_period_end,
    cancel_at_period_end = coalesce(p_cancel, false), updated_at = now()
  from business_builder.orders o
  where m.order_id = o.id and o.access_token = p_token and m.stripe_subscription_id = p_sub;
  return found;
end; $$;

create or replace function public.bb_extra_record(p_token uuid, p_session_id text, p_amount integer, p_member boolean, p_livemode boolean, p_brief jsonb) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; new_id uuid;
begin
  if p_session_id !~ '^cs_(test|live)_[A-Za-z0-9]{10,200}$' or p_amount is null or p_amount <= 0 then
    return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  insert into business_builder.extras (order_id, stripe_session_id, livemode, amount_aud_cents, member_price, brief)
  values (o.id, p_session_id, coalesce(p_livemode, false), p_amount, coalesce(p_member, false), coalesce(p_brief, '{}'::jsonb))
  on conflict (stripe_session_id) do nothing returning id into new_id;
  return jsonb_build_object('ok', true, 'id', new_id);
end; $$;

-- The build page: everything it had, plus membership, monthly drops and extras.
create or replace function public.bb_delivery(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; reqs jsonb; m business_builder.memberships; drops jsonb; ex jsonb;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return null; end if;
  reqs := coalesce(o.meta->'change_requests', '[]'::jsonb);
  m := business_builder.latest_membership(o.id);
  select coalesce(jsonb_agg(jsonb_build_object('period', d.period, 'drop', d.drop, 'at', d.delivered_at) order by d.period desc), '[]'::jsonb)
    into drops from business_builder.member_drops d where d.order_id = o.id and d.delivered_at is not null;
  select coalesce(jsonb_agg(jsonb_build_object('id', e.id, 'status', e.status, 'brief', e.brief, 'product_token', e.product_token,
      'build', case when e.status = 'delivered' then e.build end, 'at', coalesce(e.delivered_at, e.created_at)) order by e.created_at desc), '[]'::jsonb)
    into ex from business_builder.extras e where e.order_id = o.id;
  return o.build || jsonb_build_object('_meta', jsonb_build_object(
    'product_token', o.product_token,
    'delivered_at', o.delivered_at,
    'changes_until', o.delivered_at + interval '30 days',
    'changes_left', greatest(0, 3 - jsonb_array_length(reqs)),
    'changes', reqs,
    'member', case when m.id is null then null else jsonb_build_object('status', m.status, 'until', m.current_period_end,
                   'cancelling', m.cancel_at_period_end, 'since', m.started_at) end,
    'drops', drops,
    'extras', ex));
end; $$;

-- Quick start links work for extras too: same brand, the extra's own product.
create or replace function public.bb_product(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; e business_builder.extras;
begin
  select * into o from business_builder.orders where product_token = p_token and delivered_at is not null;
  if o.id is not null then
    return jsonb_build_object('name', o.build->'name', 'look', o.build->'look', 'template', o.build->'template',
                              'product', o.build->'product', 'lead_magnet', o.build->'lead_magnet');
  end if;
  select * into e from business_builder.extras where product_token = p_token and status = 'delivered';
  if e.id is null then return null; end if;
  select * into o from business_builder.orders where id = e.order_id;
  return jsonb_build_object('name', o.build->'name', 'look', o.build->'look', 'template', o.build->'template',
                            'product', e.build->'product', 'lead_magnet', null);
end; $$;

-- Queues for the build task (service role only)
create or replace view business_builder.member_queue as
select o.id as order_id, o.access_token, o.email, coalesce(l.first_name, split_part(o.customer_name, ' ', 1)) as first_name,
       m.status, m.current_period_end, m.cancel_at_period_end, m.livemode,
       (select max(period) from business_builder.member_drops d where d.order_id = o.id) as last_period,
       to_char(now() at time zone 'Australia/Melbourne', 'YYYY-MM') as this_period
from business_builder.orders o
join lateral (select * from business_builder.memberships mm where mm.order_id = o.id order by mm.started_at desc limit 1) m on true
left join business_builder.reveal_leads l on l.id = o.lead_id;

create or replace view business_builder.extras_queue as
select e.id, e.order_id, e.status, e.brief, e.member_price, e.livemode, e.created_at, e.meta, e.stripe_session_id,
       o.access_token, o.email, coalesce(l.first_name, split_part(o.customer_name, ' ', 1)) as first_name, o.build as parent_build
from business_builder.extras e
join business_builder.orders o on o.id = e.order_id
left join business_builder.reveal_leads l on l.id = o.lead_id;

revoke all on business_builder.member_queue, business_builder.extras_queue from anon, authenticated;
revoke all on function public.bb_member_join(uuid, text, text, text, text, text, timestamptz, boolean, boolean), public.bb_member_sub(uuid),
  public.bb_member_set(uuid, text, text, timestamptz, boolean), public.bb_extra_record(uuid, text, integer, boolean, boolean, jsonb) from public;
grant execute on function public.bb_member_join(uuid, text, text, text, text, text, timestamptz, boolean, boolean), public.bb_member_sub(uuid),
  public.bb_member_set(uuid, text, text, timestamptz, boolean), public.bb_extra_record(uuid, text, integer, boolean, boolean, jsonb),
  public.bb_delivery(uuid), public.bb_product(uuid) to anon;
