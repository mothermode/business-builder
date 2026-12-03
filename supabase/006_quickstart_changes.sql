-- Quick start links (a product-only link, separate from the private build page) and change requests.
alter table business_builder.orders add column if not exists product_token uuid not null default gen_random_uuid();
create unique index if not exists orders_product_token on business_builder.orders(product_token);
create unique index if not exists orders_access_token on business_builder.orders(access_token);

create or replace function public.bb_delivery(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; reqs jsonb;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null;
  if o.id is null then return null; end if;
  reqs := coalesce(o.meta->'change_requests', '[]'::jsonb);
  return o.build || jsonb_build_object('_meta', jsonb_build_object(
    'product_token', o.product_token,
    'delivered_at', o.delivered_at,
    'changes_until', o.delivered_at + interval '30 days',
    'changes_left', greatest(0, 3 - jsonb_array_length(reqs)),
    'changes', reqs));
end; $$;

create or replace function public.bb_product(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders;
begin
  select * into o from business_builder.orders where product_token = p_token and delivered_at is not null;
  if o.id is null then return null; end if;
  return jsonb_build_object('name', o.build->'name', 'look', o.build->'look', 'template', o.build->'template',
                            'product', o.build->'product', 'lead_magnet', o.build->'lead_magnet');
end; $$;

create or replace function public.bb_request_change(p_token uuid, p_part text, p_note text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; reqs jsonb;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  reqs := coalesce(o.meta->'change_requests', '[]'::jsonb);
  if now() > o.delivered_at + interval '30 days' then return jsonb_build_object('ok', false, 'error', 'expired'); end if;
  if jsonb_array_length(reqs) >= 3 then return jsonb_build_object('ok', false, 'error', 'used'); end if;
  if p_part not in ('name','price','look','product','audience','content','other') or length(coalesce(p_note,'')) < 3 or length(p_note) > 1500 then
    return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  reqs := reqs || jsonb_build_array(jsonb_build_object('part', p_part, 'note', p_note, 'at', now(), 'status', 'waiting'));
  update business_builder.orders set meta = meta || jsonb_build_object('change_requests', reqs) where id = o.id;
  return jsonb_build_object('ok', true, 'left', 3 - jsonb_array_length(reqs));
end; $$;

grant execute on function public.bb_delivery(uuid), public.bb_product(uuid), public.bb_request_change(uuid, text, text) to anon;
