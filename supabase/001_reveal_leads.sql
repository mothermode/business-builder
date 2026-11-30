-- Launchwell free reveal leads. Same pattern as bb_save_lab_run: a private table in the
-- business_builder schema, written only through a narrow SECURITY DEFINER function, so the
-- publishable key in the browser can insert a lead but never read any.
create table if not exists business_builder.reveal_leads (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  first_name text not null,
  email text not null,
  consent boolean not null default false,
  answers jsonb not null,
  reveal jsonb
);
alter table business_builder.reveal_leads enable row level security;
revoke all on business_builder.reveal_leads from anon, authenticated;

create or replace function public.bb_save_reveal(p_first_name text, p_email text, p_consent boolean, p_answers jsonb, p_reveal jsonb)
returns uuid
language plpgsql
security definer
set search_path to ''
as $function$
declare new_id uuid;
begin
  if char_length(coalesce(p_first_name, '')) = 0 or char_length(p_first_name) > 60 then
    raise exception 'invalid name';
  end if;
  if p_email !~* '^[^@\s]+@[^@\s]+\.[^@\s]+$' or char_length(p_email) > 200 then
    raise exception 'invalid email';
  end if;
  if octet_length(p_answers::text) > 20000 or octet_length(coalesce(p_reveal::text, '')) > 60000 then
    raise exception 'payload too large';
  end if;
  -- flood guard: at most 200 reveals per hour
  if (select count(*) from business_builder.reveal_leads where created_at > now() - interval '1 hour') >= 200 then
    raise exception 'rate limit';
  end if;
  insert into business_builder.reveal_leads (first_name, email, consent, answers, reveal)
  values (p_first_name, lower(p_email), coalesce(p_consent, false), p_answers, p_reveal)
  returning id into new_id;
  return new_id;
end;
$function$;
revoke all on function public.bb_save_reveal(text, text, boolean, jsonb, jsonb) from public;
grant execute on function public.bb_save_reveal(text, text, boolean, jsonb, jsonb) to anon, authenticated;
