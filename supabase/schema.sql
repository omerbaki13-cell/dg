-- Supabase > SQL Editor'da çalıştır
create table if not exists public.files (
  code         text primary key,
  name         text not null,
  size         bigint not null,
  delete_token text not null,
  created_at   timestamptz not null default now()
);

-- Tabloyu dışarıdan erişime kapat (sunucu service key ile erişir)
alter table public.files enable row level security;

-- Dosyalar için PRIVATE bucket
insert into storage.buckets (id, name, public)
values ('files', 'files', false)
on conflict (id) do nothing;
