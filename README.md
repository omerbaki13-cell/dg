# dg
<<<<<<< HEAD

Terminalden çalışan MediaFire benzeri dosya paylaşım servisi.
Sunucu: FastAPI (Render) · Depolama/DB: Supabase · İstemci: `dg` (Linux)

## Kurulum

### 1) Supabase
1. supabase.com'da proje aç.
2. SQL Editor'da `supabase/schema.sql` dosyasını çalıştır.
3. Project Settings > API: `Project URL` ve `service_role` anahtarını al.

### 2) Render
1. New > Blueprint > bu repoyu seç (`render.yaml` otomatik okunur).
2. Env değerleri: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `API_KEY` (kendi uydur, uzun olsun).

### 3) İstemci (Linux)
```bash
pipx install "git+https://github.com/omerbaki13-cell/dg.git#subdirectory=cli"
dg config --server https://SERVIS.onrender.com --key API_KEY_DEGERIN
```

## Kullanım
```bash
dg up foto.jpg        # yükle, link + kod verir
dg get KOD            # indir
dg get KOD -o yeni.jpg
dg info KOD
dg ls                 # yüklediklerin
dg rm KOD             # sil
```

Not: Render free plan 15 dk boşta kalınca uyur, ilk istek ~30 sn sürebilir.
İndirme için API anahtarı gerekmez, yüklemek için gerekir.
=======
"dg" is mediafire copy ( not )
>>>>>>> 68b37d989898bb84b8b4a4b1f7828ab60248f6cc
