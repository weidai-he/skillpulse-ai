# Deployment and recovery runbook

## Local demonstration

Follow [Compose setup](../README.md#start-postgresql-and-pgvector-with-compose) with an ignored .env and a dedicated database. Check ports 3000 and 8000 are free. Do not log expanded Compose configuration. Run from the root after setting POSTGRES_PASSWORD.

```sh
docker compose config --quiet
docker compose up --build --wait
curl -fsS http://127.0.0.1:8000/api/v1/health
curl -fsS http://127.0.0.1:8000/api/v1/ready
curl -fsS "http://127.0.0.1:3000/api/v1/analytics/workspace?mode=demo"
docker compose exec -T backend uv run --no-sync alembic current
docker compose exec -T backend uv run --no-sync python -m skillpulse.db.seed
docker compose down
```

Expect head 0004, 3,626 synthetic ads and created=false on replay. Down preserves the volume. The Compose database account owns the demo database. Never reuse that credential or automatic seed command for a research deployment.

## Proposed AWS deployment

No resources provisioned. Start with local SQLite for interviews. If approved, price the minimum task CPU and RAM, database, storage, load balancer, outbound networking, backups and logs in the intended region. Set a budget alert and deletion date first. Keep inference local and disable external providers. A single small staging instance and one task per service trade availability for cost. Evaluate redundancy and recovery objectives before public traffic.

1. Build Dockerfile and frontend/Dockerfile from their respective contexts in trusted CI. Scan images, push to private ECR and record digests. Use separate ECS task definitions for web, API and one-off migrations. Serve HTTPS to the web service behind authentication and request limits. Restrict API ingress to the web service and database ingress to authorized tasks.
2. Select private encrypted RDS PostgreSQL with verified [extension support](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.PostgreSQL.CommonDBATasks.Extensions.html). Check `SELECT default_version FROM pg_available_extensions WHERE name='vector'` before creating the database schema. Have an authorized administrator enable vector. Use a migration role for `uv run --no-sync alembic upgrade head` once per release. Use separate least-privilege runtime readers and the [career grants](../infrastructure/career-reader.sql). Verify write denial with the actual runtime login.
3. Inject server secrets at runtime. Set SKILLPULSE_ENV=production, SKILLPULSE_LOG_LEVEL=INFO, SKILLPULSE_DATABASE_URL and SKILLPULSE_CAREER_READER_URL using postgresql+psycopg URLs with hostname validation, sslmode=verify-full and a mounted CA. Set API_ORIGIN to the private API origin on the web task. Leave SKILLPULSE_DEMO_DATABASE_URL unset unless providing a second migrated demonstration store. See [.env.example](../.env.example). Compose forwards only its declared settings.
4. Run intake and indexing as separate controlled jobs. The API image includes AI libraries, no weights or ML group. Mount verified MiniLM files read-only for search. Salary serving requires a separately built ML environment and trusted, digest-checked model. Keep SKILLPULSE_CAREER_PROVIDER=extractive and external text permissions off.
5. Deploy compatible API and web revisions. Test availability, demo separation, a filtered API response and refusal paths. Use [ECS rollback](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html) to a previously healthy digest. Roll back code only with a compatible schema. Use additive migrations and preserve the old schema through the rollback window.

## Operations

Use /api/v1/health for liveness and /api/v1/ready for schema and database readiness. Monitor reader access, embedding freshness and model availability separately. Send JSON route templates and status to restricted logs with finite retention. Exclude bodies, URL queries, credentials and uploaded files at every layer. Alert on sustained 5xx, latency, saturation, failed batch checkpoints, stale coverage and backup failures. In-process throttling needs a shared gateway limit before scaling.

Take an encrypted snapshot before migrations. Enable automated backups and exercise [point-in-time restore](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html) to an isolated instance. For local rehearsal use a POSIX shell with the running demo stack and a private backup destination.

```sh
umask 077
docker compose exec -T db pg_dump -U skillpulse -Fc skillpulse > "$HOME/skillpulse.dump"
docker compose exec -T db createdb -U skillpulse restore_drill
docker compose exec -T db pg_restore -U skillpulse --exit-on-error --no-owner -d restore_drill < "$HOME/skillpulse.dump"
docker compose exec -T db psql -U skillpulse -d restore_drill -c "SELECT version_num FROM alembic_version" -c "SELECT count(*) FROM job_postings"
```

Use a new name and dump path for each drill. Verify extension, permissions, provenance, row totals, release hashes and sample queries. Rebuild indexes from authorized inputs if needed. Quiesce writers, reconcile changes, redirect secrets, restart tasks and verify health before reopening. Preserve the old instance until sign-off. Record elapsed recovery and data loss against approved targets. This drill remains unexecuted.

