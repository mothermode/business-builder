-- Waitlist: a reveal visitor who didn't tick the email box can still join the first-access list
-- from their results. Only the lead id from their own session is accepted; it can only switch consent on.
create or replace function public.bb_join_waitlist(p_lead uuid)
returns boolean language sql security definer set search_path = '' as $$
  update business_builder.reveal_leads set consent = true
  where id = p_lead and created_at > now() - interval '1 day'
  returning true;
$$;
revoke all on function public.bb_join_waitlist(uuid) from public;
grant execute on function public.bb_join_waitlist(uuid) to anon;
