# SwarmTask – Docker Swarm feladatkezelő

Egyszerű webes feladatkezelő alkalmazás a Felhőszámítás projektfeladathoz. A felület feladatok létrehozását, listázását, késznek jelölését és törlését, valamint statisztikák megjelenítését biztosítja. Az adatok PostgreSQL-adatbázisban tárolódnak.

**Repository:** [KITÖLTENDŐ: GitHub URL]  
**Nyilvános URL:** [KITÖLTENDŐ: aktuális HTTPS tunnel URL]  
**Állapot:** a telepítés és a kötelező tesztek végleges igazolása még szükséges.

## Architektúra

```mermaid
flowchart TD
    U[Böngésző] --> T[Cloudflare Quick Tunnel]
    T -->|localhost:8080| F[Nginx frontend · 1 replika]
    U -->|helyi 8080| F
    subgraph S[Docker Swarm · overlay hálózat]
      F -->|/api · backend:5000| B[Flask API · 2 replika]
      B -->|db:5432| D[PostgreSQL · 1 replika]
      D --> V[(postgres-data volume)]
      K[Docker secret: db_password] --> B
      K --> D
    end
```

| Service | Technológia | Replika | Port |
|---|---|---:|---|
| frontend | Nginx 1.28.0-alpine, HTML/CSS/JS | 1 | 8080:80 publikált |
| backend | Python 3.12.9, Flask 3.1.0, Gunicorn 23.0.0 | 2 | 5000 belső |
| db | PostgreSQL 16.8-alpine | 1 | 5432 belső |

A backend állapotmentes; a szolgáltatások név alapján kommunikálnak az `app-network` overlay hálózaton. Az adatbázis a `postgres-data` volume-ot használja. A backend és az adatbázis healthcheckkel rendelkezik, a szolgáltatások restart policy-t használnak. A tunnel nem számít a három alkalmazásszolgáltatás közé.

## Előfeltételek

- Docker Desktop Linux-konténerekkel (Windows alatt WSL2), vagy Docker Engine.
- Git, Docker Hub fiók, opcionálisan VS Code; cloudflared a külső eléréshez.
- Szabad 8080-as port, internetkapcsolat és Swarm manager jogosultság.

## Mappaszerkezet

```text
swarmtask/
  backend/   app.py, requirements.txt, Dockerfile
  frontend/  index.html, style.css, script.js, nginx.conf, Dockerfile
  docs/      dokumentacio.pdf, screenshots/
  stack.yml
  README.md
  .gitignore
```

## Build és telepítés

A projekt gyökérkönyvtárából futtasd. A példában az image-tag `1.0`; ha újabb verziót használsz, minden hivatkozást és a stack.yml-t igazítsd hozzá.

```powershell
docker --version
docker info
docker swarm init
docker node ls
docker login
docker build -t qingo22/swarmtask-backend:1.0 ./backend
docker build -t qingo22/swarmtask-frontend:1.0 ./frontend
docker push qingo22/swarmtask-backend:1.0
docker push qingo22/swarmtask-frontend:1.0
```

A `docker swarm init` csak egyszer szükséges. A `stack.yml` image mezőiben a fenti registry-nevek szerepeljenek. A secret létrehozása WSL/Bash terminálban (csak ha még nem létezik):

```bash
read -rs -p "Adatbazisjelszo: " DB_PASSWORD
printf '%s' "$DB_PASSWORD" | docker secret create db_password -
unset DB_PASSWORD
```

A WSL-ben legyen elérhető ugyanaz a Docker Engine. A secret neve `db_password`, a stack külső secretként hivatkozik rá. Ezután:

```powershell
docker secret ls
docker stack deploy -c stack.yml swarmtask
docker stack services swarmtask
docker stack ps swarmtask --no-trunc
```

Privát image-eknél a deploy parancshoz add hozzá a `--with-registry-auth` kapcsolót. Elvárt alapállapot: frontend 1/1, backend 2/2, db 1/1. Helyi elérés: http://localhost:8080. A stack deploy nem buildel image-et.

## API

| Metódus | Útvonal | Funkció |
|---|---|---|
| GET | `/api/tasks` | Feladatok listázása |
| POST | `/api/tasks` | Új feladat (`title` JSON mező) |
| PATCH | `/api/tasks/<id>` | Kész állapot váltása |
| DELETE | `/api/tasks/<id>` | Törlés |
| GET | `/api/health` | Backend és DB ellenőrzése |

## Nyilvános elérés

```powershell
winget install --id Cloudflare.cloudflared
cloudflared tunnel --url http://localhost:8080
```

A kiírt `https://...trycloudflare.com` címet másik hálózatról is ellenőrizd. A tunnel és a Docker Desktop maradjon futva a bemutató alatt.
