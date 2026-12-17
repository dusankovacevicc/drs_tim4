# Platforma za razmenu planinarskih staza (DRS 2026/2027)

Tim: Daniel, Igor, Dušan, Luka

## Struktura
```
backend/    Flask Engine (app factory, blueprints, SQLAlchemy)
  app/
    models/     SQLAlchemy modeli
    config.py   podesavanja iz .env
frontend/   React + Vite
  src/
    api/        axios pozivi ka Engine-u
    context/    React context-i
    components/ zajednicke komponente
    pages/      stranice
docker-compose.yml  MySQL + Redis
```

## Pokretanje
```
docker compose up -d                 # MySQL + Redis

cd backend
cp .env.example .env
pipenv install --dev
pipenv run python run.py             # http://localhost:5000/api/health

cd frontend
cp .env.example .env
npm install
npm run dev                          # http://localhost:5173
```

## Git pravila
- `main` je uvek ispravan; niko ne pushuje direktno na njega.
- Svako radi na svojoj grani: `feature/<sta-radis>` (npr. `feature/trails-crud`).
- Kad zavrsis: push grane -> Pull Request -> bar jedan clan pregleda -> merge.
- Pre rada uvek: `git checkout main && git pull`, pa `git checkout -b feature/...`.
- Svaka celina je svoj blueprint u `backend/app/<celina>/`. Nove blueprinte registrujte u `backend/app/__init__.py`, nove modele importujte u `backend/app/models/__init__.py`.
