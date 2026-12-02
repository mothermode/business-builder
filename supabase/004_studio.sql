-- Build studio: after paying, the buyer chooses her name, look, product, template and topics.
-- The Stripe checkout session id is the studio's key (unguessable, only the buyer has it).
alter table business_builder.orders add column if not exists suggestions jsonb;
alter table business_builder.orders add column if not exists studio jsonb;
alter table business_builder.orders add column if not exists studio_done_at timestamptz;
alter table business_builder.orders add column if not exists build jsonb;
alter table business_builder.orders add column if not exists delivered_at timestamptz;
alter table business_builder.orders add column if not exists access_token uuid not null default gen_random_uuid();

create or replace function public.bb_studio_context(p_session_id text)
returns jsonb language plpgsql security definer set search_path to '' as $function$
declare o business_builder.orders; l business_builder.reveal_leads;
begin
  select * into o from business_builder.orders where stripe_session_id = p_session_id;
  if o.id is null then return null; end if;
  select * into l from business_builder.reveal_leads where id = o.lead_id;
  return jsonb_build_object(
    'first_name', coalesce(l.first_name, split_part(coalesce(o.customer_name, ''), ' ', 1)),
    'direction', o.direction,
    'answers', l.answers,
    'reveal', l.reveal,
    'suggestions', o.suggestions,
    'studio', o.studio,
    'studio_done', o.studio_done_at is not null,
    'status', o.status);
end; $function$;

create or replace function public.bb_save_suggestions(p_session_id text, p_suggestions jsonb)
returns boolean language plpgsql security definer set search_path to '' as $function$
begin
  if octet_length(p_suggestions::text) > 60000 then raise exception 'payload too large'; end if;
  update business_builder.orders set suggestions = p_suggestions
   where stripe_session_id = p_session_id and studio_done_at is null;
  return found;
end; $function$;

create or replace function public.bb_save_studio(p_session_id text, p_studio jsonb, p_done boolean)
returns boolean language plpgsql security definer set search_path to '' as $function$
begin
  if octet_length(p_studio::text) > 30000 then raise exception 'payload too large'; end if;
  update business_builder.orders
     set studio = p_studio,
         studio_done_at = case when p_done then now() else null end,
         status = case when p_done then 'studio_done' else status end
   where stripe_session_id = p_session_id and studio_done_at is null;
  return found;
end; $function$;

-- Delivered product, read by its private link token only.
create or replace function public.bb_delivery(p_token uuid)
returns jsonb language plpgsql security definer set search_path to '' as $function$
declare o business_builder.orders;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return null; end if;
  return o.build;
end; $function$;

revoke all on function public.bb_studio_context(text) from public;
revoke all on function public.bb_save_suggestions(text, jsonb) from public;
revoke all on function public.bb_save_studio(text, jsonb, boolean) from public;
revoke all on function public.bb_delivery(uuid) from public;
grant execute on function public.bb_studio_context(text) to anon, authenticated;
grant execute on function public.bb_save_suggestions(text, jsonb) to anon, authenticated;
grant execute on function public.bb_save_studio(text, jsonb, boolean) to anon, authenticated;
grant execute on function public.bb_delivery(uuid) to anon, authenticated;
