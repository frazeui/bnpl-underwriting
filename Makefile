.RECIPEPREFIX =>
K= kubectl --context k3d-bnpl -n bnpl
H= helm --kube-context k3d-bnpl -n bnpl

up: data/raw/customers.parquet
> k3d cluster list bnpl >/dev/null 2>&1 || k3d cluster create bnpl --agents 1
> k3d cluster start bnpl
> docker build -t bnpl-api:0.1 .
> docker save bnpl-api:0.1 -o /tmp/bnpl-api.tar
> k3d image import /tmp/bnpl-api.tar -c bnpl
> $(K) get namespace bnpl >/dev/null 2>&1 || $(K) create namespace bnpl
> $(K) get secret bnpl-db >/dev/null 2>&1 || $(K) create secret generic bnpl-db --from-literal=password=$$(openssl rand -hex 16)
> $(H) upgrade --install bnpl-db deploy/postgres
> $(K) rollout status statefulset/bnpl-db --timeout=300s
> $(H) upgrade --install bnpl-api deploy/bnpl-api --set-file rules=config/rules.yaml
> $(K) rollout restart deploy/bnpl-api 
> $(K) rollout status deploy/bnpl-api --timeout=180s


data/raw/customers.parquet:
> uv run python services/simulator/run.py

down:
> k3d cluster stop bnpl
api:
> docker build -t bnpl-api:0.1 .
> k3d image import bnpl-api:0.1 -c bnpl
> $(K) rollout restart deploy/bnpl-api
> $(K) rollout status deploy/bnpl-api --timeout=180s
