# Élesítés: ls-vt.hu átállítása az új oldalra (Cloudflare Pages)

## Jelenlegi állapot (nyilvános DNS alapján, 2026-12-02)

| Mi | Hol | Rekord |
|---|---|---|
| Névszerverek (DNS) | Rackhost (dns24.hu) | `ns1–ns4.dns24.hu` |
| Weboldal (WordPress) | Rackhost tárhely `wp05.rackhost.hu` | `A ls-vt.hu → 91.227.139.83`, `A www.ls-vt.hu → 91.227.139.83` |
| Levelezés (info@ls-vt.hu) | Rackhost | `MX 10 mx03.rackhost.hu`, `MX 20 alt2-mx.rackhostmx.com` |
| SPF | | `TXT "v=spf1 a mx include:_cspf.rackhost.hu ~all"` |
| DKIM / DMARC | nem találtam a szokásos neveken | a Rackhost DNS-felületén ellenőrizni |
| Domain-regisztrátor | valószínűleg Rackhost | a Rackhost ügyfélfelületén ellenőrizni |

A teljes zónát a Rackhost DNS-felületéről kell átnézni, mert kívülről nem látszik minden rekord.

## Ami kell holnapra

1. **Rackhost belépés** (LS-VT Kft. ügyfélfiókja): domain, DNS és tárhely egy helyen.
2. **Biztonsági mentés** a régi oldalról: Rackhost → tárhely → mentés (fájlok + adatbázis). WordPress-admin nem kell hozzá.
3. **Postafiókok listája** (`info@ls-vt.hu`, és ha van más), és a levelezőprogram beállítása, hogy átállás után tesztelni lehessen.
4. **Cloudflare-fiók** a cég e-mail-címével, kétlépcsős belépéssel.
5. **GitHub hozzáférés**: a Cloudflare-nek engedélyt kell adni az `Alex-design471/lsvt-web` repóhoz.
6. **Időpont**: kis forgalmú időszak (pl. este), és valaki, aki levelet tud küldeni/fogadni a teszthez.

## Lépések

1. **Cloudflare Pages**: Workers & Pages → Create → Pages → Import an existing Git repository → `lsvt-web`.
   Framework preset: None, build command: üres, output directory: üres. Deploy → próbacím: `lsvt-web.pages.dev`.
2. **Próba a pages.dev címen**: oldalak, webshop, próbarendelés, kapcsolat űrlap, admin belépés.
3. **Cloudflare → Add a site → `ls-vt.hu` → Free.** A Cloudflare beolvassa a rekordokat.
   Ellenőrizni, hogy átjött-e: a két MX, az SPF TXT, és minden további TXT/CNAME a Rackhost zónából.
   Az `A ls-vt.hu` és `A www` rekordot NEM kell átvinni (a Pages beköti).
4. **Rackhost → domain → névszerverek** átírása a Cloudflare által adott két névszerverre.
   (Előbb a 3. pont, utána ez: a .hu nyilvántartás ellenőrzi, hogy az új névszerver válaszol-e.)
5. **Pages → Custom domains**: `ls-vt.hu` és `www.ls-vt.hu` hozzáadása. HTTPS automatikus.
6. **Ellenőrzés** (átállás után, akár 24 óráig hullámzik):
   - oldalak, régi címek átirányítása (`/kapcsolat/`, `/uzlet/...`, `/termekkategoria/...`),
   - próbarendelés és üzenet → admin oldalon megjelenik,
   - **levél küldése ÉS fogadása az info@ls-vt.hu-ról/ra**.
7. **Utána**: Google Search Console (oldaltérkép: `https://ls-vt.hu/sitemap.xml`), Google Cégprofil,
   közösségi oldalak linkjei.

## Fontos

- **A Rackhost-csomagot ne mondjátok fel**, amíg a levelezés ott van: a postafiók valószínűleg a tárhelycsomag része.
  Később át lehet váltani csak levelezést tartalmazó csomagra.
- A régi WordPress az átállás után nem lesz elérhető a domainen; a mentést előtte el kell készíteni.
- Az új oldal teljesen ingyenes a Cloudflare-en; a domain éves díja marad a regisztrátornál.
