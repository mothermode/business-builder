-- Which of the three reveal directions the buyer chose (0, 1 or 2).
alter table business_builder.orders add column if not exists direction smallint check (direction between 0 and 2);
drop function if exists public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean);
create or replace function public.bb_record_order(p_session_id text, p_livemode boolean, p_product text,
  p_amount integer, p_email text, p_name text, p_lead_id uuid, p_agreed boolean, p_direction smallint default null)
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
  insert into business_builder.orders (stripe_session_id, livemode, product, amount_aud_cents, email, customer_name, lead_id, agreed_no_refunds, direction)
  values (p_session_id, coalesce(p_livemode, false), p_product, p_amount, lower(left(p_email, 200)), left(p_name, 120),
    (select id from business_builder.reveal_leads where id = p_lead_id), coalesce(p_agreed, false),
    case when p_direction between 0 and 2 then p_direction end)
  on conflict (stripe_session_id) do nothing
  returning id into new_id;
  if new_id is null then
    select id into new_id from business_builder.orders where stripe_session_id = p_session_id;
  end if;
  return new_id;
end;
$function$;
revoke all on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean, smallint) from public;
grant execute on function public.bb_record_order(text, boolean, text, integer, text, text, uuid, boolean, smallint) to anon, authenticated;
