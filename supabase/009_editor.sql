-- Buyer self-editing: save an edited build, keep the last ten versions so a save can be undone.
-- /api/delivery checks and shapes every edit (lib/editor.py) before calling bb_save_build.
create table if not exists business_builder.build_versions (
  id bigint generated always as identity primary key,
  order_id uuid not null references business_builder.orders(id) on delete cascade,
  build jsonb not null,
  saved_at timestamptz not null default now()
);
create index if not exists build_versions_order on business_builder.build_versions(order_id, id desc);
alter table business_builder.build_versions enable row level security;

create or replace function public.bb_save_build(p_token uuid, p_build jsonb) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  if jsonb_typeof(p_build) <> 'object' or jsonb_typeof(p_build->'product'->'screens') <> 'array'
     or pg_column_size(p_build) > 1500000 then
    return jsonb_build_object('ok', false, 'error', 'invalid'); end if;
  insert into business_builder.build_versions(order_id, build) values (o.id, o.build);
  delete from business_builder.build_versions where order_id = o.id and id not in
    (select id from business_builder.build_versions where order_id = o.id order by id desc limit 10);
  update business_builder.orders set build = p_build - '_meta',
    meta = meta || jsonb_build_object('edited_at', now()) where id = o.id;
  return jsonb_build_object('ok', true, 'versions', (select count(*) from business_builder.build_versions where order_id = o.id));
end; $$;

create or replace function public.bb_undo_build(p_token uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare o business_builder.orders; v business_builder.build_versions;
begin
  select * into o from business_builder.orders where access_token = p_token and delivered_at is not null for update;
  if o.id is null then return jsonb_build_object('ok', false, 'error', 'not_found'); end if;
  select * into v from business_builder.build_versions where order_id = o.id order by id desc limit 1;
  if v.id is null then return jsonb_build_object('ok', false, 'error', 'nothing'); end if;
  update business_builder.orders set build = v.build, meta = meta || jsonb_build_object('edited_at', now()) where id = o.id;
  delete from business_builder.build_versions where id = v.id;
  return jsonb_build_object('ok', true, 'versions', (select count(*) from business_builder.build_versions where order_id = o.id));
end; $$;

create or replace function public.bb_versions(p_token uuid) returns int
language sql security definer set search_path to '' as $$
  select count(*)::int from business_builder.build_versions v join business_builder.orders o on o.id = v.order_id
  where o.access_token = p_token;
$$;

revoke all on function public.bb_save_build(uuid, jsonb), public.bb_undo_build(uuid), public.bb_versions(uuid) from public;
grant execute on function public.bb_save_build(uuid, jsonb), public.bb_undo_build(uuid), public.bb_versions(uuid) to anon;
