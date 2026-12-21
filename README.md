# Облачные технологии и DevOps — лабораторные работы (модуль 2)

Студент: Табылдиев Алибек, группа ИСТП1-25. Репозиторий: https://github.com/AizekZakFoster/cloudy_lab.git

| Каталог | Содержание |
|---|---|
| `lab1-object-storage` | S3-хранилище: boto3, подписанные ссылки, версии, lifecycle, политики, шифрование, multipart |
| `lab2-block-file` | Блочное хранилище: монтирование, fstab, снимки, расширение (часть NFS — `nfs_setup.md`) |
| `lab3-postgres` | PostgreSQL: TLS, параметризованные запросы, индексы, PITR, pgbench, реплика, failover |
| `lab4-mongodb` | MongoDB: CRUD, индексы, агрегации, replica set, миграция из PostgreSQL |
| `notes-app` | Приложение заметок (лаб. 5 и 7): Dockerfile, Compose, тесты |
| `lab6-kubernetes` | Манифесты: Deployment, Service, StatefulSet+PVC, Ingress, HPA, NetworkPolicy |
| `lab7-cicd` | RBAC для CI, Helm-чарт, локальный запуск конвейера; workflow — `.github/workflows/ci-cd.yml` |
| `lab8-final` | Итоговый проект: приложение с вложениями, манифесты, скрипты данных, схема |
| `results/` | Вывод команд и измерения, на которых основан отчёт |

## Архитектура итогового проекта
![архитектура](lab8-final/docs/architecture.png)

```mermaid
flowchart LR
  U[Пользователь] --> D[DNS] --> I[Ingress x2] --> S[Service] --> P1[Pod зона A] & P2[Pod зона B] & P3[Pod зона C]
  P1 & P2 & P3 --> PG[(PostgreSQL: основной + реплика)]
  P1 & P2 & P3 --> O[(Object Storage, версии)]
  CI[CI/CD] --> R[Реестр] --> S
```

## Запуск (локальный стенд)
1. `lab8-final/scripts/pg_ha_setup.sh` и `minio_setup.sh` — данные (PostgreSQL с репликой, бакет, пользователь с минимальными правами).
2. Собрать образ из `lab8-final/app`, опубликовать в реестр с тегом коммита.
3. Создать Secret командой из комментария в `lab8-final/k8s/00-config.yaml` (**пароли в репозиторий не добавляются**), применить `k8s/*.yaml`.
4. Проверка: `curl -H 'Host: notes.lab.local' http://<адрес ingress>/ready`.
В облаке: `DB_HOST`, `S3_ENDPOINT` и `image` заменяются адресами управляемых сервисов и реестра провайдера.

После защиты: `./cleanup.sh` (локально) или удаление кластера, БД, дисков, бакетов, балансировщиков и публичных IP в консоли провайдера.
