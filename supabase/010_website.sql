-- The website add-on (A$49): a one-page sales site made from the build, at /s/<product_token>/.
-- Bought as an order bump at checkout (recorded by /api/order) or later from the build page (/api/member?f=website).
alter table business_builder.orders add column if not exists website boolean not null default false;
alter table business_builder.orders add column if not exists website_session text;

-- bb_record_order gains p_website (the bump). The old nine-argument version is replaced.
drop function if exists public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean, smallint);
create or replace function public.bb_record_order(p_session_id text, p_livemode boolean, p_product text,
  p_amount integer, p_email text, p_name text, p_lead_id uuid, p_agreed boolean, p_direction smallint default null,
  p_website boolean default false)
returns uuid
language plpgsql
security definer
set search_path to ''
as $function$
declare new_id uuid;
begin
  if p_session_id !~ '^cs_(test|live)_[A-Za-z0-9]{10,200}$' then
    raise exception 'invalid session';
  end if;
  if p_product not in ('build') or p_amount is null or p_amount <= 0 then
    raise exception 'invalid order';
  end if;
  if (select count(*) from business_builder.orders where created_at > now() - interval '1 hour') >= 200 then
    raise exception 'rate limit';
  end if;
  insert into business_builder.orders (stripe_session_id, livemode, product, amount_aud_cents, email, customer_name, lead_id, agreed_no_refunds, direction, website, website_session)
  values (p_session_id, coalesce(p_livemode, false), p_product, p_amount, lower(left(p_email, 200)), left(p_name, 120),
    (select id from business_builder.reveal_leads where id = p_lead_id), coalesce(p_agreed, false),
    case when p_direction between 0 and 2 then p_direction end,
    coalesce(p_website, false), case when coalesce(p_website, false) then p_session_id end)
  on conflict (stripe_session_id) do nothing
  returning id into new_id;
  if new_id is null then
    select id into new_id from business_builder.orders where stripe_session_id = p_session_id;
  end if;
  return new_id;
end;
$function$;
revoke all on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean, smallint, boolean) from public;
grant execute on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean, smallint, boolean) to anon, authenticated;

-- Bought later from the build page. /api/member confirms the Stripe session before calling this.
create or replace function public.bb_website_unlock(p_token uuid, p_session_id text) returns jsonb
language plpgsql security definer set search_path to '' as $$
begin
  if p_session_id !~ '^cs_(test|live)_[A-Za-z0-9]{10,200}$' then
    return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  update business_builder.orders set website = true, website_session = coalesce(website_session, p_session_id)
  where access_token = p_token and delivered_at is not null;
  if not found then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  return jsonb_build_object('ok', true);
end; $$;

-- The public site: only when the website is unlocked and the build is delivered. Nothing private goes out.
create or replace function public.bb_site(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders;
begin
  select * into o from business_builder.orders where product_token = p_token and delivered_at is not null and website;
  if o.id is null then return null; end if;
  return jsonb_build_object('name', o.build->'name', 'tagline', o.build->'tagline', 'look', o.build->'look',
    'template', o.build->'template', 'product', o.build->'product', 'sales', o.build->'sales',
    'brand', jsonb_build_object('bio', o.build->'brand'->'bio'), 'site', o.build->'site',
    'lead_magnet', case when o.build->'lead_magnet'->'product' is not null
      then jsonb_build_object('title', o.build->'lead_magnet'->'title', 'promise', o.build->'lead_magnet'->'promise', 'product', true) end);
end; $$;

-- The build page also gets the website flag.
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
    'extras', ex,
    'website', o.website));
end; $$;

-- The build task sees who bought the website (for the setup steps).
create or replace view business_builder.build_queue as
select o.id, o.status, o.email, coalesce(l.first_name, split_part(o.customer_name, ' ', 1)) as first_name,
       o.stripe_session_id, o.access_token, o.livemode, o.created_at, o.studio_done_at, o.meta,
       l.answers, l.reveal, o.studio, o.website
from business_builder.orders o
left join business_builder.reveal_leads l on l.id = o.lead_id;
revoke all on business_builder.build_queue from anon, authenticated;

revoke all on function public.bb_website_unlock(uuid, text), public.bb_site(uuid) from public;
grant execute on function public.bb_website_unlock(uuid, text), public.bb_site(uuid) to anon;
