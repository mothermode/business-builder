-- Photos for bespoke builds: an upload ticket also lets the build task make up to 16 photos through /api/photo.
alter table business_builder.upload_tickets add column if not exists photos integer not null default 0;

create or replace function public.bb_photo_ticket(p_ticket uuid) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare n integer;
begin
  update business_builder.upload_tickets set photos = photos + 1
   where ticket = p_ticket and expires_at > now() and photos < 16 returning photos into n;
  if n is null then return jsonb_build_object('ok', false); end if;
  return jsonb_build_object('ok', true, 'n', n);
end; $$;
revoke all on function public.bb_photo_ticket(uuid) from public;
grant execute on function public.bb_photo_ticket(uuid) to anon;
