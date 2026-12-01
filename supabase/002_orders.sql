-- Launchwell paid orders. Written only by /api/order after it has confirmed with Stripe that the
-- checkout session is paid. Insert only through a narrow SECURITY DEFINER function; the browser key
-- can never read orders. Stripe stays the source of truth: re-check the session before building.
create table if not exists business_builder.orders (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  stripe_session_id text not null unique,
  livemode boolean not null,
  product text not null,
  amount_aud_cents integer not null,
  email text,
  customer_name text,
  lead_id uuid references business_builder.reveal_leads (id) on delete set null,
  agreed_no_refunds boolean not null default false,
  status text not null default 'paid'
);
alter table business_builder.orders enable row level security;
revoke all on business_builder.orders from anon, authenticated;

create or replace function public.bb_record_order(p_session_id text, p_livemode boolean, p_product text,
  p_amount integer, p_email text, p_name text, p_lead_id uuid, p_agreed boolean)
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
  insert into business_builder.orders (stripe_session_id, livemode, product, amount_aud_cents, email, customer_name, lead_id, agreed_no_refunds)
  values (p_session_id, coalesce(p_livemode, false), p_product, p_amount, lower(left(p_email, 200)), left(p_name, 120),
    (select id from business_builder.reveal_leads where id = p_lead_id), coalesce(p_agreed, false))
  on conflict (stripe_session_id) do nothing
  returning id into new_id;
  if new_id is null then
    select id into new_id from business_builder.orders where stripe_session_id = p_session_id;
  end if;
  return new_id;
end;
$function$;
revoke all on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean) from public;
grant execute on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean) to anon, authenticated;
