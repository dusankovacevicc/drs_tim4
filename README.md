# Platforma za razmenu planinarskih staza (DRS 2026/2027)

Tim: Daniel, Igor, Dušan, Luka

## Struktura
```
backend/    Flask Engine (app factory, blueprints, SQLAlchemy)
  app/
    models/     SQLAlchemy modeli
    config.py   podesavanja iz .env
    emails.py   send_email(): stavlja imejl u red
  worker.py   zaseban proces koji salje imejlove
  migrations/ istorija promena baze (Flask-Migrate)
frontend/   React + Vite
  src/
    api/        axios pozivi ka Engine-u
    context/    React context-i
    components/ zajednicke komponente
    pages/      stranice
docker-compose.yml  MySQL + Redis + Engine + Client (+ email worker i Mailpit)
```

## Pokretanje
```
cp backend/.env.example backend/.env
docker compose up -d mysql redis     # samo baza i Redis, Engine pokreces sam

cd backend
pipenv install --dev
pipenv run flask db upgrade           # napravi/azurira tabele
pipenv run python run.py             # http://localhost:5000/api/health

cd frontend
cp .env.example .env
npm install
npm run dev                          # http://localhost:5173
```

Ako Windows ne prepoznaje `pipenv`, svuda umesto `pipenv ...` kucaj `python -m pipenv ...`.
Pipenv uvek pokreci iz foldera `backend/`, inace pravi nov, prazan `Pipfile`.

## Pokretanje u Docker-u
```
docker compose up -d --build         # sve 4 komponente, aplikacija je na http://localhost:5173
docker compose logs -f engine        # ispis Engine-a
docker compose stop engine client    # ugasi ih pre run.py i npm run dev (isti portovi 5000 i 5173)
```
`--build` ponovo pravi image, treba posle svake izmene koda. Migracije se pokrecu same pri startu.
Client u Docker-u je gotov build (nginx), bez automatskog osvezavanja; za rad na frontendu koristi `npm run dev`.

## Baza i migracije
Tabele vise ne pravi aplikacija pri startu, nego migracije (folder `backend/migrations`, ide na git).

- Posle svakog `git pull`: `pipenv run flask db upgrade`
- Kad promenis ili dodas model: prvo povuci `main`, pa
  ```
  pipenv run flask db migrate -m "kratak opis"   # napravi fajl u migrations/versions, PROCITAJ ga
  pipenv run flask db upgrade                    # primeni ga na bazu
  ```
  Fajl migracije ide u isti commit sa modelom.
- Greska `Table 'users' already exists`: bazu je napravio stari `db.create_all()`. Oznaci da prvu
  migraciju vec imas, pa izvrsi ostale (podaci ostaju):
  ```
  pipenv run flask db stamp d287ff9c863f         # "users" migracija; ne "head", on bi preskocio i novije
  pipenv run flask db upgrade
  pipenv run flask db check                      # treba: No new upgrade operations detected
  ```
  Ako `check` prijavi razlike, obrisi bazu (i lokalne podatke): `docker compose down -v`,
  `docker compose up -d mysql redis`, pa `pipenv run flask db upgrade`.
- Greska `Multiple head revisions`: dvoje je napravilo migraciju u isto vreme. Spoji ih sa
  `pipenv run flask db merge heads -m "merge"`, pa `flask db upgrade`, i komituj i taj fajl.

## Slike
`from app.uploads import save_image, delete_image` - `save_image(request.files["image"], "trails")` cuva
sliku u `backend/uploads/trails/` i vraca URL (`/api/uploads/trails/...`) koji se upisuje u bazu.
Na frontendu: `<img src={mediaUrl(url)} />` (`src/api/client.js`). U Docker-u slike su u volume-u `uploads`.

## Autentifikacija (API)
| Metod | Putanja | Opis |
|---|---|---|
| POST | `/api/auth/register` | registracija, uloga PLANINAR |
| POST | `/api/auth/login` | `accessToken` + `user`; 401 sa `attemptsLeft`, 429 sa `blockedSeconds` posle 3 promasaja |
| POST | `/api/auth/logout` | token ide na crnu listu u Redis-u do svog isteka |
| GET | `/api/auth/me` | trenutni korisnik (401 i ako je nalog obrisan) |

Admin nalog: `pipenv run flask create-admin` (pita imejl i lozinku; postojeceg korisnika unapredi u admina).
Javni prikaz korisnika (npr. profil autora): `user.to_public_dict()`, bez imejla, adrese i datuma rodjenja.

Frontend: `const { user, setUser, logout, refreshUser } = useAuth()` iz `src/context/useAuth.js`.
Rute u `App.jsx`: `<ProtectedRoute />` = samo prijavljeni, `<ProtectedRoute roles={["ADMIN"]} />` = samo admin.
Kad Engine vrati 401 (istekao ili opozvan token, obrisan nalog), korisnik se sam odjavljuje i ide na prijavu.
Redis kljucevi: `auth:fail:<email>`, `auth:block:<email>` (TTL 15 min), `auth:blacklist:<jti>` (TTL do isteka tokena).

## Profil (API)
| Metod | Putanja | Opis |
|---|---|---|
| PUT | `/api/users/me` | izmena profila; lozinka opciono (`currentPassword` + `newPassword`) |
| POST/DELETE | `/api/users/me/image` | upload (`multipart`, polje `image`) / brisanje profilne slike |
| GET | `/api/users/me/role-request` | poslednji zahtev za ulogu autora (ili `null`) |
| POST | `/api/users/me/role-request` | planinar salje zahtev za autora (`message` opciono) |

## Staze (API)
GET je javan. Novu stazu pravi samo korisnik sa ulogom AUTOR, a menja je i brise samo autor te staze (ostali, i admin, dobijaju 403).
| Metod | Putanja | Opis |
|---|---|---|
| GET | `/api/trails` | lista, najnovije prve: `{trails, total, page, pages}` (skraceni podaci); filteri i strane ispod |
| GET | `/api/trails/mountains` | `{mountains}`: masivi koji imaju bar jednu stazu (za filter) |
| GET | `/api/trails/<id>` | `{trail}` sa svim podacima; 404 ako ne postoji |
| POST | `/api/trails` | nova staza (JSON), vraca 201 i `{trail}` |
| PUT | `/api/trails/<id>` | izmena; salju se sva polja, ne samo promenjena |
| DELETE | `/api/trails/<id>` | brise stazu, njene ocene, komentare i slike; vraca 204 |
| POST / DELETE | `/api/trails/<id>/image` | upload (`multipart`, polje `image`) / brisanje slike staze; vraca `{trail}` |

Parametri liste (svi opcioni): `q` (deo naziva), `mountain`, `difficulty`, `trailType`, `authorId`, `page`, `perPage` (12, najvise 50).

Polja za POST i PUT (sva obavezna, osim oznaka):
- Tekst: `name` (3-150), `mountain` (2-80), `equipment` (2-2000).
- `trailType`: `KRUZNA`, `JEDNOSMERNA`, `USPON_NA_VRH`, `GREBENSKA`, `UZ_REKU`
- `difficulty`: `LAKA`, `SREDNJA`, `ZAHTEVNA`
- `season`: `PROLECE`, `LETO`, `JESEN`, `ZIMA`, `CELA_GODINA`
- `departureTime`: `RANO_JUTRO`, `JUTRO`, `PREPODNE`, `POPODNE`
- Brojevi: `lengthKm` (0.1-500), `elevationGainM` (0-9000), `highestPointM` (0-8849), `durationMinutes` (1-10080),
  `groupSizeMin` i `groupSizeMax` (1-100), `peakLatitude` i `peakLongitude` (koordinate najvise tacke, za prognozu).
- `steps`: deonice rute redom, niz od 1 do 30 tekstova (svaki do 1000 karaktera).
- Oznake (`true`/`false`, podrazumevano `false`): `isMarked`, `hasWaterSource`, `hasMountainHut`, `kidFriendly`, `petsAllowed`.

Neispravni podaci vracaju 400 sa `errors` (polje -> poruka). Ista pravila su na dva mesta, menjaj ih zajedno:
`backend/app/trails/validators.py` i `frontend/src/utils/trailValidation.js`.
Frontend: `/staze` i `/staze/:id` su javne, `/staze/nova` i `/staze/:id/izmena` samo za autora.

## Ocene, omiljene i komentari (API)
Sve pod `/api/trails/<id>/...`. GET je javan (prijavljenom vraca i njegove podatke), ostalo trazi prijavu.
Autor ne ocenjuje i ne dodaje u omiljene svoju stazu (403).
| Metod | Putanja | Opis |
|---|---|---|
| GET | `/api/trails/<id>/rating` | `{average, count, mine}` |
| PUT | `/api/trails/<id>/rating` | `{"value": 1-5}`, daje ili menja svoju ocenu |
| DELETE | `/api/trails/<id>/rating` | povlaci svoju ocenu |
| GET | `/api/trails/<id>/favorite` | `{count, isFavorite}` |
| PUT / DELETE | `/api/trails/<id>/favorite` | dodaje / uklanja iz omiljenih |
| GET | `/api/trails/favorites?page=&perPage=` | moje omiljene staze, poslednja dodata prva |
| GET | `/api/trails/<id>/comments?perPage=&before=` | komentari, najnoviji prvi; `before=<id>` za "Ucitaj jos", `hasMore` |
| POST | `/api/trails/<id>/comments` | `title` (do 100), `text` (do 2000), `image` opciono (multipart); autoru staze ide imejl |
| DELETE | `/api/trails/<id>/comments/<cid>` | svoj komentar, admin bilo koji |

## Admin panel (API)
Sve rute traze ulogu ADMIN. Frontend: `/admin/zahtevi` i `/admin/korisnici`.
| Metod | Putanja | Opis |
|---|---|---|
| GET | `/api/admin/users?q=&role=` | lista korisnika, pretraga po imenu/imejlu i filter po ulozi |
| DELETE | `/api/admin/users/<id>` | brisanje naloga sa stazama i slikama (ne sebe i ne drugih admina) |
| GET | `/api/admin/role-requests?status=PENDING\|ALL` | zahtevi za ulogu autora |
| POST | `/api/admin/role-requests/<id>/approve` | odobri: korisnik postaje AUTOR i dobija imejl |
| POST | `/api/admin/role-requests/<id>/reject` | odbij uz `reason` (obavezan, 3-500 karaktera); korisnik dobija imejl |

Zastita ruta: `@role_required()` iz `app/auth/decorators.py` = samo prijavljen,
`@role_required(Role.ADMIN)` = samo admin. Uloga se cita iz baze, korisnik je posle u `g.current_user`.
Token se na frontendu cuva u `localStorage` pod kljucem `accessToken` (`TOKEN_KEY` u `src/api/client.js`);
axios ga sam dodaje u svaki zahtev.

## Imejl
Engine ne salje imejl sam, nego ga stavi u red u Redis-u, a salje ga zaseban proces `backend/worker.py`.
```python
from app.emails import send_email
send_email(user.email, "Zahtev za autora je odobren", "Sada mozete da dodajete staze.")
```
- U Docker-u worker radi sam (servis `email-worker`), a svi poslati imejlovi se vide na http://localhost:8025 (Mailpit).
- Lokalno: `docker compose up -d mysql redis mailpit`, pa u novom terminalu `pipenv run python worker.py`.
- Proba: `pipenv run flask test-email ana@primer.rs`, pa pogledaj http://localhost:8025.
- Imejlovi koji nisu poslati (ni posle 3 pokusaja, ili su neispravni) ostaju u Redis listi `email:failed`.
- Pravi SMTP u Docker-u: napravi `.env` pored `docker-compose.yml` (ne ide na git) sa
  `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_TLS=1`, `SMTP_USER=...`, `SMTP_PASSWORD=...` (app password) i po zelji `SMTP_FROM=Ime <adresa>`.

## WebSocket (real-time)
Flask-SocketIO, zajednicki za sve. Frontend se povezuje sa JWT tokenom posle prijave (AuthContext),
a Engine ga stavlja u sobu `user:<id>`, i admina jos u sobu `admins`. Odjavljen token se odbija.
- Backend: `from app.realtime import emit_to_user, emit_to_admins` pa `emit_to_user(id, "dogadjaj", data)`.
- Zaseban proces (worker): `SocketIO(message_queue=REDIS_URL).emit("dogadjaj", data, to="user:5")`.
- Frontend: `useSocketEvent("dogadjaj", (data) => ...)` iz `src/realtime/socket.js`.

| Dogadjaj | Kome | Kada |
|---|---|---|
| `role_request:new` | admins | planinar poslao zahtev za autora |
| `role_request:decided` | admins i podnosilac | admin odobrio ili odbio zahtev |
| `role_request:removed` | admins | obrisan korisnik koji je imao zahtev na cekanju |
| `account:deleted` | obrisani korisnik | admin obrisao nalog (frontend ga odjavljuje) |

## Git pravila
- `main` je uvek ispravan; niko ne pushuje direktno na njega.
- Svako radi na svojoj grani: `feature/<sta-radis>` (npr. `feature/trails-crud`).
- Kad zavrsis: push grane -> Pull Request -> bar jedan clan pregleda -> merge.
- Pre rada uvek: `git checkout main && git pull`, pa `git checkout -b feature/...`.
- Svaka celina je svoj blueprint u `backend/app/<celina>/`. Nove blueprinte registrujte u `backend/app/__init__.py`, nove modele importujte u `backend/app/models/__init__.py`.
