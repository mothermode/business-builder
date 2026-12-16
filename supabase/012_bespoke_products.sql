-- Bespoke products (Dec 2026): each product is one self-contained HTML file, designed for that business alone.
-- The file is what the buyer downloads and keeps. A starter link on launchwellco.com serves it for 60 days so she can sell
-- from day one; after she hosts it herself she pastes her new address and the starter link forwards there for good.
-- Everything here is new (no existing function or table is changed), so builds made with the old engine keep working.

create table if not exists business_builder.product_files (
  order_id uuid not null references business_builder.orders(id) on delete cascade,
  part text not null check (part ~ '^(product|free|x:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$'),   -- x:<extra id> is an extra product's file
  html text not null check (octet_length(html) between 500 and 4000000),
  updated_at timestamptz not null default now(),
  primary key (order_id, part)
);
create table if not exists business_builder.product_file_versions (
  id bigint generated always as identity primary key,
  order_id uuid not null references business_builder.orders(id) on delete cascade,
  part text not null,
  html text not null,
  saved_at timestamptz not null default now()
);
create index if not exists product_file_versions_order on business_builder.product_file_versions(order_id, part, id desc);
create table if not exists business_builder.upload_tickets (
  ticket uuid primary key default gen_random_uuid(),
  order_id uuid not null references business_builder.orders(id) on delete cascade,
  part text not null check (part ~ '^(product|free|x:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$'),   -- x:<extra id> is an extra product's file
  expires_at timestamptz not null default now() + interval '45 minutes'
);
alter table business_builder.product_files enable row level security;
alter table business_builder.product_file_versions enable row level security;
alter table business_builder.upload_tickets enable row level security;

-- When the starter link ends: 60 days after the buyer was sent her build (the build task stamps meta.starter_until then).
create or replace function business_builder.starter_until(o business_builder.orders) returns timestamptz
language sql stable set search_path to '' as $$
  select coalesce((o.meta->>'starter_until')::timestamptz, o.delivered_at + interval '62 days');
$$;

-- Where a file belongs: the order itself, or one of its extras (part x:<extra id>). Null when the extra isn't this order's.
create or replace function business_builder.file_home(o business_builder.orders, p_part text,
  out product_token uuid, out starter_until timestamptz, out moved_url text, out extra_id uuid)
language plpgsql stable set search_path to '' as $$
declare e business_builder.extras;
begin
  if p_part like 'x:%' then
    select * into e from business_builder.extras x where x.id = substr(p_part, 3)::uuid and x.order_id = o.id;
    if e.id is null then return; end if;
    product_token := e.product_token; extra_id := e.id; moved_url := e.meta->>'moved_url';
    starter_until := coalesce((e.meta->>'starter_until')::timestamptz, coalesce(e.delivered_at, now()) + interval '62 days');
  else
    product_token := o.product_token;
    moved_url := o.meta->>(case when p_part = 'free' then 'moved_free_url' else 'moved_url' end);
    starter_until := business_builder.starter_until(o);
  end if;
end; $$;

-- The build task asks for a ticket (SQL only, never callable from the site), then PUTs the file to /api/upload?ticket=...
create or replace function business_builder.upload_ticket(p_order uuid, p_part text) returns uuid
language sql security definer set search_path to '' as $$
  insert into business_builder.upload_tickets(order_id, part) values (p_order, p_part) returning ticket;
$$;
revoke all on function business_builder.upload_ticket(uuid, text), business_builder.file_home(business_builder.orders, text),
  business_builder.starter_until(business_builder.orders) from public, anon, authenticated;

create or replace function public.bb_upload_file(p_ticket uuid, p_html text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare t business_builder.upload_tickets;
begin
  select * into t from business_builder.upload_tickets where ticket = p_ticket and expires_at > now();
  if t.ticket is null then return jsonb_build_object('ok', false, 'error', 'ticket'); end if;
  if octet_length(p_html) not between 500 and 4000000 then return jsonb_build_object('ok', false, 'error', 'size'); end if;
  insert into business_builder.product_files(order_id, part, html) values (t.order_id, t.part, p_html)
    on conflict (order_id, part) do update set html = excluded.html, updated_at = now();
  return jsonb_build_object('ok', true, 'part', t.part, 'bytes', octet_length(p_html));
end; $$;

-- The buyer's own copy (build page, editor, download). Null when there is no bespoke file for that part.
create or replace function public.bb_file(p_token uuid, p_part text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; f business_builder.product_files; h record;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return null; end if;
  select * into f from business_builder.product_files where order_id = o.id and part = p_part;
  if f.order_id is null then return null; end if;
  select * into h from business_builder.file_home(o, p_part);
  if h.product_token is null then return null; end if;
  return jsonb_build_object('html', f.html, 'updated_at', f.updated_at, 'starter_until', h.starter_until,
    'moved_url', h.moved_url, 'product_token', h.product_token,
    'versions', (select count(*) from business_builder.product_file_versions v where v.order_id = o.id and v.part = p_part));
end; $$;

-- The starter link (/p/<product_token>/, and /free/). The token is the order's or an extra's.
-- state: live (html sent), moved (forward to url), ended, or null (no bespoke file: the older engine serves it).
create or replace function public.bb_starter(p_token uuid, p_part text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; e business_builder.extras; f business_builder.product_files; h record; v_part text := p_part;
begin
  select * into o from business_builder.orders where product_token = p_token and delivered_at is not null;
  if o.id is null then
    select * into e from business_builder.extras where product_token = p_token and status = 'delivered';
    if e.id is null or p_part = 'free' then return null; end if;
    select * into o from business_builder.orders where id = e.order_id;
    v_part := 'x:' || e.id::text;
  elsif p_part not in ('product', 'free') then return null;
  end if;
  select * into f from business_builder.product_files where order_id = o.id and part = v_part;
  if f.order_id is null then return null; end if;
  select * into h from business_builder.file_home(o, v_part);
  if coalesce(h.moved_url, '') <> '' then return jsonb_build_object('state', 'moved', 'url', h.moved_url); end if;
  if now() > h.starter_until then return jsonb_build_object('state', 'ended'); end if;
  return jsonb_build_object('state', 'live', 'html', f.html);
end; $$;

create or replace function public.bb_save_file(p_token uuid, p_part text, p_html text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; f business_builder.product_files;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  select * into f from business_builder.product_files where order_id = o.id and part = p_part;
  if f.order_id is null or octet_length(p_html) not between 500 and 4000000 then return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  insert into business_builder.product_file_versions(order_id, part, html) values (o.id, p_part, f.html);
  delete from business_builder.product_file_versions where order_id = o.id and part = p_part and id not in
    (select id from business_builder.product_file_versions where order_id = o.id and part = p_part order by id desc limit 5);
  update business_builder.product_files set html = p_html, updated_at = now() where order_id = o.id and part = p_part;
  update business_builder.orders set meta = meta || jsonb_build_object('edited_at', now()) where id = o.id;
  return jsonb_build_object('ok', true, 'versions', (select count(*) from business_builder.product_file_versions where order_id = o.id and part = p_part));
end; $$;

create or replace function public.bb_undo_file(p_token uuid, p_part text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; v business_builder.product_file_versions;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  select * into v from business_builder.product_file_versions where order_id = o.id and part = p_part order by id desc limit 1;
  if v.id is null then return jsonb_build_object('ok', false, 'error', 'nothing'); end if;
  update business_builder.product_files set html = v.html, updated_at = now() where order_id = o.id and part = p_part;
  delete from business_builder.product_file_versions where id = v.id;
  return jsonb_build_object('ok', true, 'versions', (select count(*) from business_builder.product_file_versions where order_id = o.id and part = p_part));
end; $$;

-- "I've moved it": her new address. The starter link forwards there from then on. An empty url clears it.
create or replace function public.bb_set_moved(p_token uuid, p_part text, p_url text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; h record; k text := case when p_part = 'free' then 'moved_free_url' else 'moved_url' end; v jsonb;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  if coalesce(p_url, '') <> '' and (p_url !~ '^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s"<>]*)?$' or length(p_url) > 300
     or p_url ~* '^https://([a-z0-9-]+\.)?launchwellco\.com') then
    return jsonb_build_object('ok', false, 'error', 'url'); end if;
  v := case when coalesce(p_url, '') = '' then '{}'::jsonb else jsonb_build_object(k, p_url, 'moved_at', now()) end;
  if p_part like 'x:%' then
    select * into h from business_builder.file_home(o, p_part);
    if h.extra_id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
    update business_builder.extras set meta = (meta - k) || v where id = h.extra_id;
  else
    update business_builder.orders set meta = (meta - k) || v where id = o.id;
  end if;
  return jsonb_build_object('ok', true, 'url', coalesce(p_url, ''));
end; $$;

-- Starter link reminders for the build task: who is due which reminder (30, 14 or 3 days before the end), not yet moved.
create or replace view business_builder.starter_reminders as
select o.id, o.email, o.access_token, o.product_token, coalesce(l.first_name, split_part(o.customer_name, ' ', 1)) as first_name,
       business_builder.starter_until(o) as starter_until, d.days as reminder
from business_builder.orders o
left join business_builder.reveal_leads l on l.id = o.lead_id
cross join (values (30), (14), (3)) as d(days)
where o.status = 'delivered' and o.livemode
  and exists (select 1 from business_builder.product_files f where f.order_id = o.id and f.part = 'product')
  and coalesce(o.meta->>'moved_url', '') = ''
  and now() between business_builder.starter_until(o) - make_interval(days => d.days) and business_builder.starter_until(o) - make_interval(days => d.days) + interval '36 hours'
  and not coalesce(o.meta->'starter_reminded', '[]'::jsonb) @> to_jsonb(d.days);
revoke all on business_builder.starter_reminders from anon, authenticated;

revoke all on function public.bb_upload_file(uuid, text), public.bb_file(uuid, text), public.bb_starter(uuid, text),
  public.bb_save_file(uuid, text, text), public.bb_undo_file(uuid, text), public.bb_set_moved(uuid, text, text) from public;
grant execute on function public.bb_upload_file(uuid, text), public.bb_file(uuid, text), public.bb_starter(uuid, text),
  public.bb_save_file(uuid, text, text), public.bb_undo_file(uuid, text), public.bb_set_moved(uuid, text, text) to anon;
