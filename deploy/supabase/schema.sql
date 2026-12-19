-- =========================================================================
-- 주차각 · 프로 사전예약 + 간편가입(카카오·네이버·구글) 스키마 (제안 · 아직 미실행)
--   대상: Supabase Auth (무료 플랜, 프로젝트 리전 ap-northeast-2 서울 권장)
--   실행 위치: Supabase Dashboard > SQL Editor 에서 전체 붙여넣고 RUN
--
-- 설계 요지
--   1) 로그인(간편가입)만 하면 auth.users 에 계정이 생기고, 트리거가
--      public.profiles 와 public.pro_preorders 를 자동으로 만든다.
--      → "간편 가입 = 회원 등록 + 프로 사전예약(얼리버드 평생 30%) 완료"를 한 동작으로.
--   2) pro_preorders 는 본인 행만 읽을 수 있고, 남의 이메일·이메일 목록은 못 본다.
--   3) 앱은 로그인 직후 rpc('complete_pro_preorder') 를 한 번 더 불러
--      pro_preorder=true · 얼리버드 태그 · 동의 시각을 확정한다(재호출해도 안전).
--   4) 계정 탈퇴: 앱 설정 > 회원 탈퇴 → rpc('delete_my_account') → auth.users 삭제
--      → 외래키 ON DELETE CASCADE 로 pro_preorders·profiles 도 함께 파기(Play 회원탈퇴 정책).
-- =========================================================================

-- ---------------------------------------------------------------- 회원 프로필(최소)
create table if not exists public.profiles (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  email       text,
  nickname    text,
  provider    text,                              -- 'kakao' | 'naver' | 'google'
  created_at  timestamptz not null default now()
);

-- ---------------------------------------------------------------- 프로 사전예약
create table if not exists public.pro_preorders (
  user_id       uuid primary key references auth.users(id) on delete cascade,
  email         text not null,
  pro_preorder  boolean not null default true,   -- 프로 사전예약 여부
  early_bird    text not null default 'lifetime_30', -- 얼리버드 평생 30% 태그
  source        text,                            -- 유입: 'kakao' | 'naver' | 'google'
  consent_at    timestamptz not null default now(), -- 출시 알림·얼리버드 혜택 수신 동의 시각
  created_at    timestamptz not null default now()
);

alter table public.profiles      enable row level security;
alter table public.pro_preorders enable row level security;

-- 본인 행만 조회(수정·삭제는 RPC/트리거로만)
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles
  for select to authenticated using (user_id = auth.uid());

drop policy if exists "pro_preorders_select_own" on public.pro_preorders;
create policy "pro_preorders_select_own" on public.pro_preorders
  for select to authenticated using (user_id = auth.uid());

-- INSERT/UPDATE/DELETE 정책은 두지 않는다(직접 쓰기 차단). 아래 SECURITY DEFINER 함수만 쓴다.

-- ---------------------------------------------------------------- 신규 가입 자동 등록
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
declare
  v_provider text;
  v_email    text;
  v_nickname text;
begin
  v_provider := coalesce(new.raw_app_meta_data->>'provider', 'email');
  v_email    := coalesce(new.email, new.raw_user_meta_data->>'email');
  v_nickname := coalesce(
    new.raw_user_meta_data->>'nickname',
    new.raw_user_meta_data->>'full_name',
    new.raw_user_meta_data->>'name'
  );

  insert into public.profiles (user_id, email, nickname, provider)
  values (new.id, v_email, v_nickname, v_provider)
  on conflict (user_id) do update
    set email = coalesce(excluded.email, public.profiles.email),
        nickname = coalesce(excluded.nickname, public.profiles.nickname),
        provider = coalesce(excluded.provider, public.profiles.provider);

  -- 이메일을 받을 수 있는 가입자는 바로 사전예약 행을 만든다(추가 클릭 0).
  if v_email is not null and length(trim(v_email)) > 0 then
    insert into public.pro_preorders (user_id, email, pro_preorder, early_bird, source)
    values (new.id, v_email, true, 'lifetime_30', v_provider)
    on conflict (user_id) do update
      set email = excluded.email,
          pro_preorder = true,
          source = coalesce(public.pro_preorders.source, excluded.source);
  end if;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------- 사전예약 확정(재호출 안전)
create or replace function public.complete_pro_preorder()
returns jsonb
language plpgsql
security definer set search_path = public
as $$
declare
  v_uid    uuid := auth.uid();
  v_email  text;
  v_nick   text;
  v_prov   text;
  v_row    public.pro_preorders;
begin
  if v_uid is null then
    raise exception 'not authenticated' using errcode = 'P0001';
  end if;

  select email, raw_user_meta_data->>'nickname', coalesce(raw_app_meta_data->>'provider','email')
    into v_email, v_nick, v_prov
    from auth.users where id = v_uid;

  if v_email is null or length(trim(v_email)) = 0 then
    return jsonb_build_object('ok', false, 'reason', 'no_email');
  end if;

  insert into public.profiles (user_id, email, nickname, provider)
  values (v_uid, v_email, v_nick, v_prov)
  on conflict (user_id) do update set email = excluded.email, provider = excluded.provider;

  insert into public.pro_preorders (user_id, email, pro_preorder, early_bird, source, consent_at)
  values (v_uid, v_email, true, 'lifetime_30', v_prov, now())
  on conflict (user_id) do update
    set email = excluded.email,
        pro_preorder = true,
        early_bird = 'lifetime_30',
        source = coalesce(public.pro_preorders.source, excluded.source),
        consent_at = now()
  returning * into v_row;

  return jsonb_build_object('ok', true, 'email', v_row.email, 'pro_preorder', v_row.pro_preorder,
                            'early_bird', v_row.early_bird, 'consent_at', v_row.consent_at);
end;
$$;
revoke all on function public.complete_pro_preorder() from public;
grant execute on function public.complete_pro_preorder() to authenticated;

-- ---------------------------------------------------------------- 회원 탈퇴(Play 정책)
create or replace function public.delete_my_account()
returns jsonb
language plpgsql
security definer set search_path = public
as $$
declare
  v_uid uuid := auth.uid();
begin
  if v_uid is null then
    raise exception 'not authenticated' using errcode = 'P0001';
  end if;
  delete from auth.users where id = v_uid;   -- profiles·pro_preorders 는 cascade 삭제
  return jsonb_build_object('ok', true);
end;
$$;
revoke all on function public.delete_my_account() from public;
grant execute on function public.delete_my_account() to authenticated;

-- ---------------------------------------------------------------- 운영 확인용(대시보드 전용)
-- select count(*) as preorders from public.pro_preorders;
-- select source, count(*) from public.pro_preorders group by 1 order by 2 desc;
