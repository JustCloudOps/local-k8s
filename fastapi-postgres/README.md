# fastapi-postgres

A FastAPI contact form (name, email, phone) that saves to Postgres, deployed with Helm.

```
app/                      FastAPI app + Alembic migrations (container image)
chart/                    Helm chart: app Deployment, Postgres StatefulSet, migration Job
```

## Deploy

```sh
docker build -t contacts-app:0.1.1 app
helm install contacts ./chart -n contacts --create-namespace
```

Open http://contacts.localhost

## How the pieces connect

```
browser → Traefik Ingress → Service contacts-app → 2 FastAPI pods
                                                      │ POSTGRES_HOST=contacts-postgres
                                                      ▼
                            Service contacts-postgres (headless) → StatefulSet pod → PVC
```

- **Secret `contacts-postgres`** holds `POSTGRES_USER/PASSWORD/DB`. The postgres image and
  the app both load it with `envFrom`.
- **StatefulSet + volumeClaimTemplates** gives Postgres a PVC that survives pod restarts
  and `helm uninstall`. Delete it explicitly: `k delete pvc -n contacts -l app=contacts-postgres`.
- **Migration Job** is a Helm hook (`post-install,pre-upgrade`) that runs `alembic upgrade head`.

## Changing the schema

FastAPI doesn't do migrations; Alembic does (Django's `makemigrations` / `migrate` equivalent).

1. Edit `app/models.py` (e.g. add a column).
2. Generate a migration by diffing models against the live DB:
   ```sh
   k port-forward -n contacts svc/contacts-postgres 5432:5432   # in another terminal
   cd app
   POSTGRES_USER=contacts POSTGRES_PASSWORD=local-dev-only POSTGRES_DB=contacts \
     alembic revision --autogenerate -m "add company column"
   ```
   Always read the generated file in `alembic/versions/` before using it.
3. Rebuild with a new tag and upgrade. The pre-upgrade hook migrates before new pods start:
   ```sh
   docker build -t contacts-app:0.2.0 app
   helm upgrade contacts ./chart -n contacts --set app.image.tag=0.2.0
   ```

Because old pods keep running during a rollout, make schema changes backward compatible
(add a nullable column first, start using it in a later release; drop columns last).

## Useful commands

```sh
k get all,pvc -n contacts
k logs -n contacts job/contacts-migrate
k exec -it -n contacts contacts-postgres-0 -- psql -U contacts -c 'select * from contacts;'
```

## Not production-ready on purpose

- The password lives in `values.yaml`. Real setups use External Secrets, Sealed Secrets,
  or SOPS, or a managed database.
- A single Postgres pod has no replication or backups. Real setups use an operator
  (CloudNativePG) or a managed database.
