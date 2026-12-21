export BASE=lab-base:3.12 PG_IMAGE=lab-postgres:16 NGINX_IMAGE=lab-nginx:1
echo "DB_PASSWORD=$(head -c 9 /dev/urandom | od -An -tx1 | tr -d ' \n')" > .env; . ./.env
run(){ echo "\$ $*"; eval "$@" 2>&1; }
run "docker build -q --network host --build-arg BASE=$BASE -t notes-app:1.0 ."
run "docker images notes-app"
run "docker history notes-app:1.0 --format '{{.Size}}\t{{.CreatedBy}}' | cut -c1-90 | head -10"
run "docker compose --progress quiet build --build-arg BASE=$BASE app >/dev/null || DOCKER_BUILDKIT=1 docker tag notes-app:1.0 notes-app-app"
docker tag notes-app:1.0 notes-app-app
run "docker compose --progress quiet up -d --no-build"
sleep 20
run "curl -s http://localhost:8000/health"
run "curl -s -X POST http://localhost:8000/notes -H 'Content-Type: application/json' -d '{\"title\":\"Из контейнера\",\"body\":\"работает\"}'"
run "curl -s http://localhost:8000/notes"
run "curl -s -i http://localhost:8088/health | grep -E 'HTTP|Server|status'"
run "docker compose ps --format 'table {{.Service}}\t{{.Status}}'"
run "docker compose --progress quiet down"; run "docker compose --progress quiet up -d --no-build"; sleep 15
run "curl -s http://localhost:8000/notes"
run "docker compose --progress quiet down -v"; run "docker compose --progress quiet up -d --no-build"; sleep 20
run "curl -s http://localhost:8000/notes"
run "docker compose --progress quiet stop db"
run "curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8000/notes"
run "curl -s -w ' %{http_code}\n' http://localhost:8000/health"
run "docker compose --progress quiet down -v"
run "docker run -d --name notes --memory 128m --cpus 0.5 -p 8000:8000 notes-app:1.0"; sleep 8
run "docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}' notes"
run "docker inspect notes --format 'Memory={{.HostConfig.Memory}} NanoCpus={{.HostConfig.NanoCpus}} health={{.State.Health.Status}}'"
run "docker exec notes id"
run "docker history --no-trunc notes-app:1.0 | grep -c '$DB_PASSWORD'"
run "docker image inspect notes-app:1.0 --format '{{.Config.Env}}'"
run "docker rm -f notes"
run "docker tag notes-app:1.0 localhost:5000/alibek/notes-app:1.0"
run "docker push -q localhost:5000/alibek/notes-app:1.0"
run "docker rmi localhost:5000/alibek/notes-app:1.0 >/dev/null && docker pull -q localhost:5000/alibek/notes-app:1.0"
run "docker build -q --network host --build-arg BASE=$BASE -f Dockerfile.multistage -t notes-app:multi ."
run "docker images --format 'table {{.Repository}}:{{.Tag}}\t{{.Size}}' | grep -E 'REPO|notes-app:|lab-base'"
rm .env
