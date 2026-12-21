#!/usr/bin/env bash
# Локальный аналог ci-cd.yml: те же стадии и условия needs. Запуск: run_pipeline.sh <каталог-репозитория> <событие: pull_request|push>
REPO=$1; EVENT=$2; cd "$REPO/notes-app" || exit 2
SHA=$(git -C "$REPO" rev-parse HEAD); T=${SHA:0:7}
KC=/tmp/ci.kubeconfig; NS=${NS:-notes}
stage(){ local n=$1; shift; local s=$(date +%s.%N); echo "::group:: $n"; "$@"; local rc=$?; printf '::endgroup:: %s: rc=%s, %.1f с\n' "$n" $rc $(echo "$(date +%s.%N)-$s" | bc); return $rc; }
test_job(){ flake8 app.py tests --max-line-length 100 && pytest -q; }
build_job(){ docker build -q --network host --build-arg BASE=lab-base:3.12 --build-arg COMMIT_SHA=$SHA -t localhost:5000/notes-app:$T . >/dev/null && docker push -q localhost:5000/notes-app:$T >/dev/null && echo "образ localhost:5000/notes-app:$T опубликован"; }
scan_job(){ pip-audit -r requirements.txt --progress-spinner off; }
deploy_job(){
  export KUBECONFIG=$KC
  kubectl -n $NS set image deployment/notes-app app=172.17.0.1:5000/notes-app:$T || return 1
  kubectl -n $NS rollout status deployment/notes-app --timeout=${ROLLOUT_TIMEOUT:-90s}
}
rollback_job(){ KUBECONFIG=$KC kubectl -n $NS rollout undo deployment/notes-app; KUBECONFIG=$KC kubectl -n $NS rollout status deployment/notes-app --timeout=120s; }
echo "== коммит $T, событие $EVENT"
stage test test_job || { echo "== test: FAILED -> build и deploy пропущены (needs: test)"; exit 1; }
if [ "$EVENT" = push ]; then
  stage build build_job || exit 1
  stage scan scan_job || { echo "== scan: FAILED -> выкатка заблокирована"; exit 1; }
  stage deploy deploy_job || { echo "== deploy: FAILED -> запускается шаг отката (if: failure())"; stage rollback rollback_job; exit 1; }
else
  echo "== событие pull_request: build/deploy в main не выполняются (staging-выкатка задана в ci-cd.yml)"
fi
