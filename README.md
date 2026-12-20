# Platforma za razmenu planinarskih staza (DRS 2026/2027)

Tim: Daniel, Igor, Dušan, Luka

## Struktura
```
backend/    Flask Engine (app factory, blueprints, SQLAlchemy)
  app/
    models/     SQLAlchemy modeli
    config.py   podesavanja iz .env
  migrations/ istorija promena baze (Flask-Migrate)
frontend/   React + Vite
  src/
    api/        axios pozivi ka Engine-u
    context/    React context-i
    components/ zajednicke komponente
    pages/      stranice
docker-compose.yml  MySQL + Redis + Engine + Client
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

## Git pravila
- `main` je uvek ispravan; niko ne pushuje direktno na njega.
- Svako radi na svojoj grani: `feature/<sta-radis>` (npr. `feature/trails-crud`).
- Kad zavrsis: push grane -> Pull Request -> bar jedan clan pregleda -> merge.
- Pre rada uvek: `git checkout main && git pull`, pa `git checkout -b feature/...`.
- Svaka celina je svoj blueprint u `backend/app/<celina>/`. Nove blueprinte registrujte u `backend/app/__init__.py`, nove modele importujte u `backend/app/models/__init__.py`.
