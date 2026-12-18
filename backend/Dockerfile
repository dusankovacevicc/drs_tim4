FROM python:3.15-slim

# 0.0.0.0 = primaj zahteve i van kontejnera; DEBUG=0 gasi Flask debugger
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 DEBUG=0

WORKDIR /app

# Prvo samo spisak paketa: dok se on ne promeni, Docker koristi kes i ne instalira ponovo
RUN pip install --no-cache-dir pipenv
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy

COPY . .

EXPOSE 5000

# Pri svakom startu prvo azurira bazu, pa pokrece server
CMD ["sh", "-c", "flask db upgrade && exec python run.py"]
