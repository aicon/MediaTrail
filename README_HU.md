<div align="center">
  <img src="img/mediatrail-icon-v2-dark.png" width="250" height="250">


# MediaTrail

[🇺🇸 English description (README in English)](README.md)

[![Verzió](https://img.shields.io/badge/verzió-0.28.01-blue.svg)](https://github.com/aicon/MediaTrail/releases)
[![Licenc: AGPL v3](https://img.shields.io/badge/Licenc-AGPL_v3-green.svg)](LICENSE)
[![Docker Image](https://img.shields.io/badge/docker-ghcr.io%2Faicon%2Fmediatrail-blue?logo=docker)](https://github.com/aicon/MediaTrail/pkgs/container/mediatrail)
[![Dokumentáció](https://img.shields.io/badge/docs-mediatrail--docs-brightgreen.svg)](https://aicon.github.io/mediatrail-docs/hu/)
[![Támogatás Ko-fi-n](https://img.shields.io/badge/Ko--fi-Támogatás-ff5e5b?logo=ko-fi)](https://ko-fi.com/aiconwg)

**Önállóan üzemeltethető személyes médiakatalógus és digitális krónika mindarról, amit megnézel, elolvasol vagy végigjátszol.**

  <img src="demo_img/demo_dark.png" alt="MediaTrail képernyőkép">
  <img src="demo_img/demo_light.png" alt="MediaTrail képernyőkép">
</div>

## Próbáld ki a demót

Nézz körül a MediaTrailben telepítés nélkül:

**Demó URL:** [https://demo-mediatrail.776515.xyz/](https://demo-mediatrail.776515.xyz/)

- **Felhasználónév:** `demo`
- **Jelszó:** `Demo-user-1!`

> ⚠️ **Megjegyzés:** A demó csak megtekintésre szolgál. A belépés működik, a módosítások le vannak tiltva. Ne tárolj itt fontos adatot.

---

A MediaTrail egy önállóan üzemeltethető webes alkalmazás filmek, tévésorozatok, évadok, epizódok, animék, mangák, videojátékok, könyvek, képregények és társasjátékok egy helyen történő követésére és rendszerezésére. Gondozd a gyűjteményedet, jegyezz fel fontos dátumokat, értékeld a műveket, kövesd nyomon az előrehaladásodat, állíts össze egyéni listákat, és fedezd fel a személyes statisztikáidat.

A projekt a [Yamtrack](https://github.com/FuzzyGrim/Yamtrack) független leágazásaként (forkjaként) indult útjára, olyan képességekkel gazdagodva, mint a beépített REST API, a részletes epizód-előzmények, az élő Most nézem sáv, a Nuvio-szinkron, az Emby élő lejátszáskövetés, a választható külső adatlap-linkek, a választható hibrid ajánló (TMDB / IMDb / Gemini AI), az egyéni lista-jelvény, a rendszer/világos/sötét téma, valamint a többnyelvű kezelőfelület (angol, német, spanyol, francia, magyar, olasz).

---

## Főbb funkciók

- **Minden műnek saját lapja van:** Filmek, sorozatok, animék, mangák, videojátékok, könyvek, képregények és társasjátékok. Rögzíthetsz személyes értékelést, megtekintési állapotot, előrehaladást, számlálhatod az ismétléseket, megadhatsz kezdő- és záródátumot, valamint egyéni jegyzeteket fűzhetsz hozzájuk.
- **Évadok és teljes újranézési előzmények:** Az évadokat egymástól függetlenül követheted nyomon. Egyetlen epizódhoz több önálló megtekintési bejegyzést is fűzhetsz, mindegyikhez saját időbélyeggel és jegyzettel. A filmek és sorozatok áttekinthetően elkülönülnek egymástól.
- **Napló (Journal):** Napról napra átnézheted, mit néztél, olvastál vagy játszottál — poszterekkel, állapotjelzőkkel és relatív időbélyegekkel.
- **Részletesebb statisztikák:** Asztali nézetben egy sorban az összefoglaló kártyák, a diagramfeliratok a választott nyelven, plusz Folyamatban, Értékelt arány és fogyasztási bontás.
- **Részletes műveletnapló:** Lépésről lépésre visszakövetheted az eseményeket: mikor adtál hozzá egy tételt a gyűjteményedhez, mikor kezdted el nézni vagy olvasni, és mikor értél a végére vagy kezdted elölről.
- **Egyéni tételek kézi rögzítése:** Tetszés szerint felvehetsz egyedi bejegyzéseket akkor is, ha az online katalógusok egyike sem ismeri az adott művet.
- **Együttműködés és megosztott listák:** Bármilyen célra létrehozhatsz tematikus listákat, és a szerkesztésbe bevonhatod a szerver többi felhasználóját is.
- **Közelgő megjelenések és naptár:** Mindig szem előtt tarthatod a várható bemutatókat a külső alkalmazásokba exportálható iCalendar (`.ics`) hivatkozás és az automatikus Apprise-értesítések (Discord, Telegram, ntfy, Slack, e-mail stb.) segítségével.
- **Több felhasználó, teljesen elkülönülő gyűjtemények:** Minden felhasználó saját, elszeparált médiatárat kezel. A belépés történhet helyi jelszóval vagy közösségi / OIDC azonosítóval (Google, GitHub, Discord) a django-allauth modulon keresztül.
- **Többnyelvű kezelőfelület:** Fiókonként választható nyelv — Automatikus (böngésző), angol, német, spanyol, francia, magyar vagy olasz. A TMDB-ből érkező katalógusszövegek nyelve továbbra is a `TMDB_LANG` környezeti változót követi.
- **Rendszer, világos és sötét téma:** Követheted az eszköz megjelenését, vagy a Beállításokban rögzíthetsz világos vagy sötét témát. A választás a fiókodhoz mentődik, és már az első kirajzolás előtt érvényesül.
- **Választható külső adatlap-linkek:** A film- és sorozatadatlapokon fiókonként bekapcsolhatod, mely profilhivatkozások jelenjenek meg — IMDb, Wikidata, Letterboxd, TVDB, Trakt, Port.hu — a Beállításokban.
- **Választható hibrid ajánló (TMDB, IMDb, AI):** Az Ajánlások fülön tetszőleges kombinációban kapcsolhatod a TMDB, az IMDb „More like this” és az opcionális Gemini AI motorokat. Az alapértelmezés a Beállítások → Ajánló források alatt állítható; az adatlap forráspilljeivel ugyanott is ki-be kapcsolhatók. A találatok egységes, deduplikált TMDB-kártyalistába rendeződnek (forrásjelvényekkel). Először a TMDB jelenik meg, az IMDb/AI a háttérben töltődik. A Befejezett és a Folyamatban lévő címek sosem kerülnek az ajánlások közé. A Geminihez saját, titkosítva tárolt API-kulcs kell az Integrációk → Gemini fülön. Az IMDb és AI válaszok 30 napig a tartós SQLite adatbázisban cache-elődnek.
- **Egyéni lista-jelvény:** A poszterkártyákon és az adatlapokon a jobb felső sarokban ugyanaz a sötét, lekerekített státusz-chip jelenik meg, mint bal oldalon, korall színű bookmark ikonnal, ha a cím már szerepel valamelyik egyéni listádon.
- **Előzmények importálása, Nuvio-integrációval:** Beemelheted a profilodat közvetlenül a Nuvióból (akár csak az új tételek hozzáadásával, akár a meglévők frissítésével), titkosított hitelesítő adatokkal és automatikus ütemezéssel. A szinkronizáció elérhető a Trakt, SIMKL, MyAnimeList, AniList és Kitsu rendszerekkel is. A Trakt webexport ZIP is importálható ellenőrzéssel és előnézettel. A teljes gyűjteményedet bármikor exportálhatod vagy importálhatod CSV formátumban, emellett feldolgozhatók az IMDb, Goodreads, Steam és HowLongToBeat listái is.
- **Beépített lejátszáskövető (Scrobbler Nuvio és médiaszerverek számára):** A MediaTrail közvetlenül magában foglalja a Stremio protokollját támogató kiegészítő-végpontot, amely külső segédkonténer nélkül fogadja a lejátszási eseményeket a támogatott társalkalmazásokból. Élő „Most nézem” sávokat jelenít meg a kezdőlapon, és a megtekintés végén automatikusan rögzíti a befejezést. A Jellyfin és a Plex webhookokon keresztül scrobbol. Az Emby a befejezéseket webhookkal rögzíti, és aktív lejátszás közben élő Most nézem sávot is mutat.
- **Korszerű REST API (előzetes változat):** Teljes értékű REST API a `/api/v1/`, OpenAPI séma a `/api/schema/`, és interaktív Swagger dokumentáció a `/api/docs/` címen. Részletes útmutató: [API_HU.md](API_HU.md) ([English](API.md)).
- **Egyetlen, önálló konténer:** Azonnal futtatható Docker Compose konfiguráció beépített Redis-kiszolgálóval. Minden adat egyetlen csatolt mappában (`db`) marad a szervereden.

---

## Előnézet: „Most nézem” és a beépített lejátszáskövető

A MediaTrail egy beépített, Stremio-protokollú scrobbler szolgáltatást tartalmaz. **Fontos megjegyezni, hogy nem tárol és nem streamel médiatartalmakat, valamint nem nyújt saját katalógust sem.** Egyszerű, megbízható eseményfogadóként működik: figyeli a lejátszókból érkező állapotváltozásokat (`start`, `pause`, `progress`, `stop`), és ezek alapján valós időben frissíti a kezdőlapodat.

Minden egyes csatlakoztatott eszköz (telefonok és tetszőleges számú televízió) saját, elkülönített sávot kap a kezdőlapon, így az egyidejű lejátszások soha nem írják felül egymást:

![Now Watching Banner](docs/screenshots/now-watching-desktop.png)

*(Kisebb kijelzőkön vagy keskenyebb ablakban kompakt formátumban is megjelenik)*

![Now Watching Compact](docs/screenshots/now-watching-narrow.png)

A sávok jól láthatóan a kezdőlapod legfelső részén helyezkednek el:

![A Most nézem sáv a kezdőlapon](docs/screenshots/now-watching-hu.png)

### Hogyan működik a lejátszáskövetés?

- **Szükséges társalkalmazások:** Mivel a hivatalos Nuvio alkalmazások nem küldenek lejátszási eseményeket, a folyamatos követéshez a kifejezetten erre a célra felkészített klienseink szükségesek: a **[NuvioTV-MT](https://github.com/aicon/NuvioTV-MT)** (Android TV) és a **[NuvioMobile-MT](https://github.com/aicon/NuvioMobile-MT)** (Android telefon és táblagép).
- **Nincs szükség plusz konténerekre:** A követőmodul közvetlenül a MediaTrail belsejében fut, így nem kell semmilyen külön hídalkalmazást vagy segédkonténert üzemeltetned.
- **Egyszerű beállítás:** Mindössze annyi a teendőd, hogy kimásolod a MediaTrail kiegészítőd manifest hivatkozását, és beilleszted a társalkalmazásban a **Beállítások → Bővítmények** menüpont alatt.
- **Több eszköz teljes elkülönítése:** Minden kliens egyedi, stabil `deviceId` azonosítót küld a csatlakozáskor, egy automatikus megnevezéssel kiegészítve (például `TV · Shield` vagy `telefon · Pixel 8`).
- **Egyedi elnevezések:** A sávok nevét közvetlenül a kezdőlapon bármikor átírhatod; a megadott egyedi név a lejátszás leállítása vagy a sáv bezárása után is megmarad.
- **Befejezés a lejátszás leállításakor:** Amikor a kliens leállítási (`stop`) eseményt küld, és az előrehaladás elérte a legalább **90%**-ot, a MediaTrail bejegyzi a befejezett megtekintést az előzményeidbe. A 90%-os határ átlépése folyamatban lévő lejátszás mellett önmagában még nem zárja le a tételt.
- **Gondos időtúllépés-kezelés:** A szüneteltetés és a leállítás kizárólag az adott eszköz sávját érinti. Ha egy lejátszót váratlanul, leállítási esemény küldése nélkül zárnak be, az inaktivitási időzítő egy idő után önműködően eltávolítja a magára hagyott sávot.

---

## Első lépések

A MediaTrail egy könnyen kezelhető, előre beállított Docker konténerként érhető el, amely magában foglalja a belső Redis-szolgáltatást is.

### Docker Compose

Hozz létre egy `docker-compose.yml` fájlt az alábbi tartalommal:

```yaml
services:
  mediatrail:
    image: ghcr.io/aicon/mediatrail:latest
    container_name: mediatrail
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      SECRET: hosszu-veletlenszeru-karaktersor
      TMDB_LANG: hu
      TMDB_API:
      TVDB_API:
      URLS:
      ADMIN_ENABLED: false
      REGISTRATION: false
      # Vedd ki a kommentjelet, ha zárt Trakt importot használsz (aktiváló kód):
      # TRAKT_API_PKCE:
      # Simkl AUTH V2 (új kapcsolásokhoz, PKCE)
      # SIMKL_V2_ID:
      # SIMKL_V2_SECRET:
      # Régi AUTH V1 (elavult ~2027. április), csak ha a V2 nincs beállítva:
      # SIMKL_ID:
      # SIMKL_SECRET:
    volumes:
      - ./db:/mediatrail/db
```

### A környezeti változók testreszabása

Nyisd meg a konfigurációs fájlt, és a példaként megadott kulcs helyére írj be egy saját értéket:

```text
SECRET=hosszu-veletlenszeru-karaktersor
```

A `SECRET` kulcshoz válassz egy biztonságos, hosszú és véletlenszerű karaktersorozatot. Amennyiben a MediaTrailt fordított proxy (reverse proxy) mögött futtatod, a `URLS` változóban add meg a nyilvános webcímedet:

```text
URLS=https://mediatrail.pelda.hu
```

A megadott címnek minden esetben tartalmaznia kell a protokollt (`https://` vagy `http://`), záró perjel vagy almappa-útvonal nélkül. Több domain esetén az értékeket vesszővel választhatod el.

#### Simkl AUTH V2

1. Nyisd meg a [Simkl fejlesztői beállításokat](https://simkl.com/settings/developer/), és hozz létre **új** AUTH V2 alkalmazást (a V1 `client_id` nem frissíthető).
2. A MediaTrailhez ajánlott a **Server apps & services**; másold ki a `client_id`-t és az egyszer megjelenő `client_secret`-et. (A **Mobile, desktop & browser apps** típus is működik PKCE-vel, secret nélkül.)
3. A redirect URI legyen pontosan: `https://sajat-host/import/simkl_private` (`URLS` + ez az útvonal).
4. Állítsd be a Compose / `.env` értékeket (a titkot inkább `*_FILE` fájlból add át):

```text
SIMKL_V2_ID=sajat-v2-ugyfelazonosito
SIMKL_V2_SECRET=sajat-v2-titok
```

5. Hozd létre újra a konténert, majd **Import → Simkl összekapcsolás**. A V1 tokenek ~2027. áprilisig élnek; V2 után kapcsolódj újra, hogy az ütemezés V2 refresh tokent tároljon.

Részletes lépések: [Környezet → Simkl AUTH V2](https://aicon.github.io/mediatrail-docs/hu/runtime/#simkl-auth-v2-kulcsok-beszerzese-es-kapcsolas). A teljes lista: [Környezet](https://aicon.github.io/mediatrail-docs/hu/runtime/).

Indítsd el a konténert:

```bash
docker compose up -d
```

Ezt követően nyisd meg a böngésződben a `http://localhost:8000` címet.

> **Tudnivaló Yamtrackről történő áttérés esetén:**  
> A MediaTrail belső tárolási útvonala `/mediatrail/db` (a korábbi `/yamtrack/db` helyett). Elegendő a meglévő helyi adatkönyvtáradat a fenti módon becsatolnod: `./db:/mediatrail/db`.

---

## Androidon telepíthető

A MediaTrail külön Android-alkalmazás nélkül is telepíthető PWA-ként. Nyisd meg a saját, HTTPS-es MediaTrail-szerveredet Androidon a Chrome böngészőben, majd válaszd a böngésző menüjében az **Alkalmazás telepítése** vagy **Hozzáadás a kezdőképernyőhöz** lehetőséget. A telepített ikon a saját MediaTrail-szerveredet nyitja meg; az alkalmazás frissül, amikor a szervered frissül.

---

## A MediaTrail és a Yamtrack viszonya

A MediaTrail egy független, nem hivatalos leágazás; **nem áll kapcsolatban az eredeti Yamtrack fejlesztőivel, és nem annak hivatalos támogatásával működik**.

### Háttér és célkitűzések
A MediaTrail fejlesztése a Yamtrack `dev` ágából indult a `v0.25.3` kiadást követően (konkrétan a 2026. július 12-i, fülekkel ellátott részletes adatlap állapotából), beépítve a `#1378`-as számú REST API előzetest és a `#1608`-as epizód-előzménykezelést.

A MediaTrail a `0.28.01` után is kisebb lépésekkel folytatódik, a stabilitást, az önálló üzemeltethetőséget és a saját funkciókat helyezve előtérbe: Nuvio, napló, statisztikák, importeszközök, Emby élő Most nézem, választható adatlap-linkek, választható hibrid ajánló (TMDB / IMDb / AI), egyéni lista-jelvény, témák, többnyelvű felület és opcionális nyilvános demó.

| Funkció | Eredeti Yamtrack (Stabil) | MediaTrail |
| :--- | :---: | :---: |
| **REST API** (`/api/v1/`) | Nincs | Van |
| **Többszöri epizód-megtekintési előzmények** | Nincs | Van |
| **Beépített Scrobbler és többeszközös „Most nézem”** | Nincs | Van |
| **Nuvio szinkronizáció és import** | Nincs | Van |
| **Emby élő Most nézem** | Nincs | Van |
| **Választható külső adatlap-linkek** (IMDb, Trakt, Port.hu, …) | Nincs | Van |
| **Választható hibrid ajánló** (TMDB + IMDb + opcionális Gemini AI; beállítások + adatlap-pill-ek) | Nincs | Van |
| **Progresszív ajánló** (először TMDB, IMDb/AI a háttérben) | Nincs | Van |
| **Ajánló kihagyja a Befejezett / Folyamatban címeket** | Nincs | Van |
| **Tartós IMDb / AI ajánló-cache** (SQLite, 30 nap) | Nincs | Van |
| **Egyéni lista-jelvény** (ugyanaz a chip, korall bookmark) | Nincs | Van |
| **Rendszer / világos / sötét téma** | Nincs | Van |
| **Többnyelvű felület** (Automatikus, angol, német, spanyol, francia, magyar, olasz) | Nincs | Van |
| **Beépített belső Redis-kiszolgáló** | Nincs *(külön szolgáltatást igényel)* | Van *(a konténer része)* |
| **Belső Python csomagnév** | `yamtrack` | `yamtrack` *(a kompatibilitás megőrzéséért)* |

---

## Kapcsolódó alkalmazások

A MediaTrail a kifejezetten hozzá fejlesztett társalkalmazásokra támaszkodik a lejátszási események valós idejű rögzítéséhez és a beépített scrobbler kiszolgálásához:

| Alkalmazás | Leírás |
| :--- | :--- |
| **[NuvioTV-MT](https://github.com/aicon/NuvioTV-MT)** | Android TV / Google TV kliens közvetlen MediaTrail scrobbler-támogatással. |
| **[NuvioMobile-MT](https://github.com/aicon/NuvioMobile-MT)** | Android telefonos és táblagépes kliens közvetlen MediaTrail scrobbler-támogatással. |

---

## Részletes dokumentáció

A részletes felhasználói kézikönyv, a telepítési útmutató és a konfigurációs példák a hivatalos dokumentációs tárban találhatók:

- **Kézikönyv:** [https://aicon.github.io/mediatrail-docs/hu/](https://aicon.github.io/mediatrail-docs/hu/)
- **API-dokumentáció:** [API_HU.md](API_HU.md) · [API.md](API.md)
- **Biztonság / függőségek:** [docs/hu/security.md](docs/hu/security.md)

A kézikönyv fejezetei: *Telepítés, Könyvtár, Live playback / Now Watching, Importálás (benne a Nuvio), Környezet és konfiguráció, Fiókok, Karbantartás és üzemeltetés.*

### Python-függőségek reprodukálása

A published image és a helyi fejlesztés a `uv.lock`-ból telepít (nincs támogatott gyökér `requirements.txt`):

```bash
uv sync --locked
```

A konténerbuild Pillowt forrásból épít Alpine Brotli ellen — részletek: `Dockerfile`, `docs/hu/security.md`.

---

## Támogatás

Ha elnyerte a tetszésedet a MediaTrail, és szívesen hozzájárulnál a rendszer karbantartásához és további fejlesztéséhez:

[![Ko-fi támogatás](https://img.shields.io/badge/Ko--fi-T%C3%A1mogat%C3%A1s-ff5e5b?style=for-the-badge&logo=ko-fi)](https://ko-fi.com/aiconwg)

---

## Licencfeltételek és AGPL-3.0 megfelelőség

A MediaTrail nyílt forráskódú szabad szoftver, amely a **GNU Affero General Public License v3.0 (AGPL-3.0)** alatt áll.  
Az eredeti Yamtrack projekt szerzői jogi jelzéseit mindvégig megőriztük. A MediaTrail saját kiegészítő szerzői jogi nyilatkozata a `NOTICE` fájlban található.

### Hálózati használatra vonatkozó rendelkezés (AGPL-3.0 13. szakasz)
Mivel a MediaTrail egy hálózaton keresztül igénybe vehető, módosított szoftver, az AGPL-3.0 licenc 13. szakasza előírja a futó változat pontos forráskódjának nyilvános felkínálását valamennyi hálózati felhasználó számára:
- Állítsd be a `MEDIATRAIL_SOURCE_URL` környezeti változót a futó verzió nyilvános HTTP(S) forráskód-elérhetőségére, mielőtt a szervert mások számára is elérhetővé tennéd a hálózaton.
- Kizárólag saját gépen futtatott, szigorúan zárt körű telepítés esetén a változó üresen hagyható.
