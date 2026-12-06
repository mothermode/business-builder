-- Free reveal cost cap. /api/reveal asks this gate BEFORE the paid AI call.
-- Per visitor (a salted hash of their IP, never the IP itself): 3 an hour, 8 a day.
-- Everyone together: 100 an hour, 500 a day. Attempts older than two days are cleared as it runs.
create table if not exists business_builder.reveal_attempts (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  visitor text not null
);
create index if not exists reveal_attempts_time on business_builder.reveal_attempts(created_at);
create index if not exists reveal_attempts_visitor on business_builder.reveal_attempts(visitor, created_at);
alter table business_builder.reveal_attempts enable row level security;
revoke all on business_builder.reveal_attempts from anon, authenticated;

create or replace function public.bb_reveal_gate(p_visitor text) returns jsonb
language plpgsql security definer set search_path to '' as $$
declare v text := left(coalesce(p_visitor, ''), 80);
begin
  if v !~ '^[0-9a-f]{16,80}$' then return jsonb_build_object('ok', false, 'reason', 'invalid'); end if;
  delete from business_builder.reveal_attempts where created_at < now() - interval '2 days';
  if (select count(*) from business_builder.reveal_attempts where created_at > now() - interval '1 hour') >= 100
     or (select count(*) from business_builder.reveal_attempts where created_at > now() - interval '1 day') >= 500 then
    return jsonb_build_object('ok', false, 'reason', 'busy'); end if;
  if (select count(*) from business_builder.reveal_attempts where visitor = v and created_at > now() - interval '1 hour') >= 3
     or (select count(*) from business_builder.reveal_attempts where visitor = v and created_at > now() - interval '1 day') >= 8 then
    return jsonb_build_object('ok', false, 'reason', 'visitor'); end if;
  insert into business_builder.reveal_attempts(visitor) values (v);
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.bb_reveal_gate(text) from public;
grant execute on function public.bb_reveal_gate(text) to anon;
