# Pika Cha: Pages → existing masing-demo (prepared, NOT deployed)

## Scope and prepared contract

- Existing droplet, reserved IP, firewall, shared `web` network and proxy; no new cloud
  resource, DB container, Terraform initialization/plan or live change in this preparation.
- One app folder/project `pika-cha`, with two services and unique network aliases:
  `pika-cha-server:3000`, `pika-cha-client:8080`. No host ports published.
- `https://pikacha.masings.com/api/…` strips **only** the leading `/api/` before
  forwarding to Express (`/users`, `/products`, `/cart`, `/orders`). Query strings survive.
  Exact `/api` gets a method-preserving 308 to `/api/`. Everything else goes to the
  static client; its image must implement SPA deep-link fallback.
- Planned public images (placeholders, NOT verified available):
  `ghcr.io/kennmasing-zuitt/pika-cha-server:1.0.0` and
  `ghcr.io/kennmasing-zuitt/pika-cha:1.0.0`. Existing Hollow Hall release workflow uses
  git `vX.Y.Z` and GHCR `X.Y.Z` without `v`; follow that naming, not a guessed `:v1.0.0`.
  Current frontend main has CI + Pages only; current server source lacks Docker/release
  workflows. Publication is a separate app-repository prerequisite, not accomplished here.
- Both published images must be non-root (verify image Config.User and running `id`).
  The frontend must be built with **`VITE_API_URL=/api`**, not an absolute old API URL;
  Vite settings are compile-time and cannot be fixed by container runtime env. Production
  build must use real API calls, not fixtures/mocks. The server image uses Node 24
  for its existing dependency requirements and built-in fetch healthcheck.
- Server hard memory limit 256 MiB, V8 old-space 192 MiB; static client 32 MiB.
  Read-only host snapshot showed 1967 MiB RAM, 836 MiB available and 463 MiB swap used.
  These are conservative demo limits, not capacity/load-test evidence. Rehearse released
  images and observe memory/OOM/restarts; revise limits only with reviewed evidence.
- DB-backed healthcheck uses existing GET `/products/active`; no invented `/health` route.
  The healthcheck must succeed against the dedicated Atlas database before `up --wait`.

## Baseline preservation (recheck before any later plan)

At preparation, no open infra PRs; checked-in pins matched running images:
Hollow Hall client `1.0.1`, server `1.3.0`; airline `1.1.2`; Dossier
`ghcr.io/aientech/dossier:v1.15.2`; other existing SHA pins, `mongo:7` and
`nginx:stable-alpine` retained unchanged. Floating upstream tags remain floating;
future pull may update them. No changes to the Hollow Hall worktree.

**Agent** must re-read open infra PRs and selected running image fields before publication
and again before apply. Do not silently roll another app back from stale main.

## User prerequisites — no secret values in chat

**User**, in the existing apps secret `masings-tf-masing-demo-infra-apps-env`, add
**`pika-cha.env`** (folder name, NOT `pika-cha-server.env`). From the masings repository
use `infra/gcp/secrets.sh apps edit pika-cha.env`. The deploy maps it to
`/srv/apps/pika-cha/.env`, which Compose consumes with `env_file: .env`.

Required secret key names: `MONGODB_STRING`, `JWT_SECRET_KEY`.
Google OAuth, if intentionally enabled: `clientID`, `clientSecret` (case-sensitive).
Generate a new high-entropy JWT secret privately (`openssl rand -base64 48` into a
protected editor/clipboard, not this chat). Do not put secrets in tfvars, image layers,
Compose `environment:`, git, command arguments or documentation. The compose file owns
public `NODE_ENV`, `PORT`, `NODE_OPTIONS` and
`callbackURL=https://pikacha.masings.com/api/users/google/callback`.

**User** creates a dedicated Atlas **project** and M0 cluster (not another database in
an existing app project). Disable automated security setup/sample data. Choose database
`pika-cha`; create a user restricted to `readWrite` on that database only; allowlist only
the droplet's outbound IPv4, not its inbound reserved IP or `0.0.0.0/0`. Insert that database
name into the Drivers URI and store it privately under `MONGODB_STRING`. No database or
user provisioning, data import, seed, or existing-data migration is authorized here.
If existing Pika Cha data must move, stop for a separately approved backup/restore plan.

**Agent**, after User confirms setup, verifies required-key presence and Atlas connectivity
without printing values, and confirms all other app secrets unchanged, under separate
access approval. This preparation did not open secrets or state.

Google OAuth console callback must exactly match the public callback URL above. Existing
server uses in-memory Express sessions and has relative success/failure redirects; this
infra change does not fix those flows, login integration, hardcoded development CORS,
SMTP or session security. Same-origin API use needs no cross-origin CORS permission.
If Google login is part of launch acceptance, rehearse the entire redirect/session flow
and block cutover if it fails; do not claim that a configured callback proves it works.
SMTP/email readiness is likewise outside this preparation.

## Validation and publication gates

**Agent** local check: `python3 scripts/verify-pika-cha.py`, then
`terraform -chdir=infra fmt -check -diff` and `git diff --check`.
The Python check uses synthetic env placeholders for old apps, empty Pika Cha env,
all app Compose templates, all custom/generated Nginx site configs and a throwaway
certificate. Real Nginx mock upstreams prove prefix stripping/query retention, exact
`/api` redirect, `/` and deep-path routing, and `/apiary` separation. It creates only
owned local disposable containers/network, no host ports, no production connections;
cleanup is read back. It is **not** an app-image, database or browser acceptance test.
Requires Python, Docker Compose, openssl and locally available `nginx:stable-alpine`.

Before deploy:
1. **Agent**, only with publication approval: app-repo Docker/release changes, reviews,
   release tags/images. Anonymous amd64 pulls, image digests, non-root identity,
   ports 3000/8080, DB-backed healthcheck, SPA refresh and build-time `/api` verified.
   Confirm exact image tags exist; placeholders alone are not permission to apply.
2. **Agent**, only with Git publication approval: commit/push/open infra PR. No commit,
   push or PR was requested for this preparation. Merge remains a separate approval.
3. **User** completes Atlas/apps-secret/optional Google setup. **Agent** verifies under
   the agreed secret-handling boundary and rechecks live pins/headroom.
4. **Agent**, only when planning is authorized: fresh plan with normal wrapper; expected
   change is `terraform_data.deploy` replacement, no droplet/IP/firewall replacement.
   Check exact actions and trigger positions (files; new app secret), not just totals.
   No plan/validate/provider init has been run in this preparation.
5. Present full side effects and obtain **separate apply approval**. Existing deploy
   uploads the whole bundle, pulls **every app**, invokes `up --wait` for every project,
   reloads the proxy, enables the existing cert timer and runs host-wide
   `docker image prune -af --filter until=24h`. Only changed services should recreate,
   but floating base tags may update. Prune can remove old rollback images based on
   build age; inventory all images/containers and prove rollback tags re-pullable before
   go. App failure stops the loop before proxy reload. This patch does not alter that loop.

## Cutover and shared certificate

1. **User** records current DNS, Pages custom domain, workflow state and public Pages
   build API setting. At preparation `pikacha.masings.com` was CNAME
   `kennmasing-zuitt.github.io` (TTL 300), Pages custom domain present and `Pages` workflow
   `.github/workflows/pages.yml` active. Do not disable Pages or alter DNS yet.
2. **Agent**, after apply approval, applies while DNS still points at Pages. Verify both
   Pika Cha services healthy, other images/uptimes unchanged, and memory/restart counts.
   Pre-DNS smoke using `curl --resolve pikacha.masings.com:443:<reserved-ip>` checks
   `/`, a SPA deep route, `/api/products/active` (JSON), authenticated workflows as agreed,
   `/api/users/details` signed out (auth refusal, not SPA HTML), and HTTP→HTTPS.
3. The existing shared `masings-apps` certificate will normally **not yet include Pika
   Cha**. Pre-DNS inspection may use `curl -k --resolve` **only for this temporary smoke**;
   it does not prove TLS readiness. Bootstrap preserves the existing certificate.
   `certs.sh` derives hostnames from every `server_name`; the new conf adds Pika Cha
   automatically, so no cert-script/timer edit is needed. Before DNS, expected output is
   `certs: waiting for DNS: pikacha.masings.com ...`, with exit 0, not certificate issuance.
4. **User**, only after accepting pre-DNS checks: replace only CNAME host `pikacha` with
   A host `pikacha` to the verified existing reserved IP. Do not change sibling/mail/root
   records. Check/remove stale conflicting AAAA records; verify authoritative + public DNS
   and CAA policy before issuance. This is an HTTP-01 cutover and may briefly have invalid
   TLS until the SAN expands; no zero-downtime TLS promise. A strict no-gap requirement
   needs a separately approved pre-issuance method (for example DNS-01), not `curl -k`.
5. **Agent**, once public A resolves correctly, runs approved
   `ssh hermes@masing-demo 'sudo /srv/bin/certs.sh'`. It verifies **every** shared hostname
   points to the reserved IP, requests expanded cert via ACME webroot on port 80, then
   reloads Nginx. Verify SAN includes Pika Cha **and all existing names**, issuer/expiry,
   normal HTTPS without `-k`, API JSON, deep link refresh and other sites unchanged.
   If any shared hostname is wrong, the script waits and cannot expand. Resolve before
   cutover. Inspect `zuitt-demo-certs.timer` and `zuitt-demo-certs.service` status/journal;
   timer runs twice daily, renews shared lineage and reloads only when renewed.
   Do not blindly force-renew repeatedly (rate limits).
6. **User**, only after successful public checks, removes Pages Custom domain in
   Settings → Pages, then Actions tab → Pages workflow → ⋯ → Disable workflow:
   https://github.com/kennmasing-zuitt/pika-cha/actions/workflows/pages.yml
   GitHub Actions source has no “None” option. This is the **User's click**, not an
   attempted token/permission workaround. **Agent** read-backs Pages `cname: null`
   and workflow `state: disabled_manually` before claiming retirement. No Pages deletion
   or workflow disabling is performed by this patch.
7. **Agent/User** publish/merge infra under the separately agreed approvals; fresh main
   plan must converge after the merge and match the applied tree. Record deployment
   evidence separately; these instructions are not a completion record.

## Rollback boundaries

**Before DNS changes:** Pages remains live. On failed staging/apply, do not change DNS
or disable Pages. With explicit rollback approval, render/apply the reviewed previous
infra configuration (all other **live** pins retained), remove the new Pika Cha proxy
conf from the deployment bundle, and reload only after `nginx -t`. Reverting files in git
alone is not a rollback: deploy unpack writes current files but does not delete stale
proxy confs or stop a removed app. Removal of `/srv/proxy/conf.d/pikacha.conf` and optional
`pika-cha` retirement require an explicit, reviewed cleanup step; never `down -v` or prune
unrelated resources. Preserve Atlas/secrets/data. Retain the client/server if needed for
inspection, or explicitly stop only `/srv/apps/pika-cha` under rollback approval.

**After DNS, before Pages retirement:** User restores the recorded CNAME, preserving
other DNS entries; Agent verifies Pages deployment, custom domain, normal HTTPS and its
prior API target before declaring recovery. DNS cache propagation is not instant. Keep
droplet serving until caches expire. Pages frontend needs a separately reachable API;
a droplet build with relative `/api` cannot simply be uploaded to Pages. If the recorded
old API target is absent/broken, DNS rollback does not restore working transactions:
use a separately approved forward fix or publish a compatible Pages build/API first.

**After Pages retirement:** User first re-enables Pages workflow and restores Custom
domain, rebuilds/deploys the last known working Pages configuration with its correct
public API URL, verifies it, **then** changes DNS back. If Pages cannot validate/issue
before DNS, explicitly schedule that TLS gap and verify after propagation; do not claim
an untested recovery is immediate. Agent verifies Pages settings/workflow and final
HTTPS. Only then approve removal/retirement of the droplet Pika Cha app as above.

Do not delete the shared certificate, proxy volume, cert timer, Atlas project, or apps
secret on rollback. Existing SAN coverage may harmlessly retain Pika Cha. If DNS moves
back to Pages while Pika Cha remains in `cert_hosts`, future shared renewal/validation
can fail. A separately reviewed cleanup must remove the stale deployed proxy configuration
and hostname from `cert_hosts`, **and reissue the shared certificate/Certbot lineage with
only the retained domains** (explicitly reviewed domain set and issuance approval).
Removing the hostname from the script alone is insufficient: `covers_all` accepts a
certificate with extra SANs, and `certbot renew` still renews the old lineage's complete
domain set. Verify the reduced lineage, all retained SANs and renewal readiness.
Never remove only certificate files. Application
rollback preserves DB writes; changing DB target after new writes requires reconciliation,
not merely restoring an old URI. No database migration/reconciliation is included here.
