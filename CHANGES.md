# Changelog

All notable changes to Harbor will be documented in this file.

## [Unreleased]

- A `GET` on the bare prefix of a public route (static, or proxy with the prefix stripped and no `public_paths`) is redirected to the prefix with a slash, so the page's relative links stay under the prefix (#10); Caddy and Flask backends

- Backends can be added with `*.yaml` files in `backends.d/` next to the config file (or `backends_dir`), so a package can add a backend such as Envoy without editing `harbor.yaml`
- A service is no longer routed without the features its sidecars stand for: when a referenced sidecar is not registered, or no backend supports all of its features, Harbor withdraws it and logs an error instead of letting the ingress route it directly
- Registering or removing a sidecar dispatches the services that reference it again, so they are routed once the sidecar arrives and withdrawn when it goes

## [0.17.0] - 2026-10-12

- fixed `cds` and `lds` race condition by introducting a delayed rewrite
- added `lds-reconcile-delay-ms` config key to controll the delay of the rewrite
- added `spa` option to static routes: unknown paths without a file extension fall back to `index.html`, served with `Cache-Control: no-cache`
- Caddy routes are ordered by prefix length, longest first, so overlapping routes such as `/app/api` and `/app` no longer depend on registration order (#3)
- Caddy backend creates the server's routes list when it does not exist yet, instead of failing to insert the first route
- Caddy routes survive `caddy reload` and Caddy restarts: Harbor checks every 10 seconds and pushes the routes Caddy lost again
- Caddy backend no longer fails a registration while Caddy is unreachable; the route is pushed once Caddy is back


## [0.16.1] - 2026-05-07

### Harbor
- Fixed `.route` watcher handling for atomic package-manager installs and renames, so files moved into place such as `*.route.dpkg-new` are loaded immediately without restarting Harbor.
- Fixed watcher unregister behavior to remove static services by the service `id` loaded from file contents rather than by filename stem.
- Added watcher regression tests covering create, delete, and move events including APT-style rename flows.

## [0.16.0] - 2026-04-04
- `Dispatcher._transform` returns multiple ingress routes when `transcoder` is present:
  - REST route — strips prefix, forwards to Envoy's listener
  - gRPC passthrough route — no strip, forwards to Envoy's listener with `protocol: http2`
- `apply` method removed from backends — startup registration now loops over `register` directly
- `test_envoy.py` added — covers cluster, route, sidecar rendering and backend lifecycle

## [0.15.2] - 2026-04-03

- More fixes around the driving of envoy.

## [0.15.1] - 2026-03-30

- Fix issues spotted during deployment


## [0.15.0] - 2026-03-29
- `protocol` field added to `Service` — explicit HTTP/2 signaling (`http2`) for gRPC upstreams, replaces implicit `kind=grpc` detection
- `strip_prefix` field added to `Service` — controls whether Caddy strips the path prefix before forwarding (default: `true`, set to `false` when delegating to Envoy)
- `Dispatcher._transform` sets `strip_prefix=False` on transformed services — Envoy always receives the full path
- `CaddyBackend.render_route` respects `strip_prefix` and `protocol` fields
- `EnvoyBackend.render_cluster` uses `protocol == "http2"` instead of `kind == "grpc"`
- `EnvoyBackend.render_route` no longer rewrites prefix to `/` — Envoy matches on full path
- `EnvoyBackend` tracks `authz_cluster` explicitly — `_has_authz` and `_build_http_filters` use it directly
- `EnvoyBackend.unregister` clears `authz_cluster` when the authz sidecar is removed

## [0.14.0] - 2026-03-28

### Harbor
- `kind=sidecar` — new service kind for infrastructure sidecars (authz, transcoder, ratelimit, etc.)
- `abilities` field on `Service` — declares what capabilities a sidecar provides
- `sidecars` field on `Service` — references sidecar ids required by a service
- `bff` field removed — replaced by `sidecars: [my-bff]` referencing a sidecar with `abilities: [authz]`
- `Dispatcher` — feature matching now driven by sidecar abilities rather than service fields
- `_find_backends_for` and `_service_features` — unified feature matching logic
- Sidecar dispatch — routes to any backend with matching features, including ingress
- Added full documentation in `docs/` directory, managed by MkDocs and viewable on GitHub

## [0.13.0] - 2026-03-26

### Harbor
- Feature-based delegation — services declare capabilities (`bff`, `transcoder`) via structured fields, backends declare what they provide via `features` list in config
- `kind=grpc` removed — plain `kind=proxy` covers gRPC, `transcoder` field signals transcoding need
- `delegate` map removed from `BackendConfig` — replaced by `features` list
- `Dispatcher._find_delegate` derives required features from service fields rather than explicit feature list
- `Dispatcher.apply` updated to use feature-based delegation

## [0.12.0] - 2026-03-22

### Harbor
- `harbor/wsgi.py` added as Gunicorn entry point (`harbor.wsgi:app`) to avoid naming conflict between `harbor/app.py` and `harbor/__init__.py`
- Dispatcher introduced in `core/dispatcher.py` — owns delegation logic, backends no longer subscribed directly to registry
- `ingress` field added to `HarborConfig` — names the front-row backend that receives all service events
- Backend-specific config dataclasses — `CaddyConfig`, `EnvoyConfig`, `FlaskConfig`
- `listener_url` property on `ProxyBackend` base class
- `factory.py` simplified to a backend registry dict
- Static dir and watcher handle missing directory gracefully instead of crashing

## [0.11.0] - 2026-03-22

### Harbor
- Added `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Prefix`, `X-Real-IP`, `Host` and `Forwarded` (RFC 7239) headers to proxied requests
- Applied consistently to both Caddy and Flask backends
- Environment variable support for all configuration options (`HARBOR_BACKEND`, `HARBOR_BACKEND_URL`, `HARBOR_BACKEND_OPTIONS`, `HARBOR_STATIC_DIR`, `HARBOR_HOST`, `HARBOR_PORT`)
- `create_app()` now callable without arguments, reads from environment — enables `harbor:app` as a Gunicorn entrypoint
- SSE stream uses a 5 second queue timeout for clean Gunicorn shutdown and keepalive heartbeat
- Hot-reload of static routes — changes to `.route` files in `routes.d/` are picked up automatically without restarting Harbor
- `load_service` extracted from `load_services` for single-file loading
- `Registry.add_static` and `Registry.remove_static` for runtime static service management
- Envoy backend skeleton — file-based xDS, CDS and LDS generation (experimental, untested)
- Multi-backend support — multiple backends can be subscribed to registry events simultaneously
- `delegate` config option — backends can forward service kinds to other backends
- `HarborConfig` and `BackendConfig` dataclasses in `core/config.py`
- Config file support (`harbor.yaml`) with env var and CLI override layers

## [0.10.0] - 2026-03-08

### Gangway
- Renamed from Bridge to Gangway throughout
- Removed Google Fonts dependency
- Removed header, added discreet fixed footer with attribution
- SSE status indicator moved to fixed top-right corner
- Harbor offline state with explanation message
- Catalog reload on SSE reconnect
- Priority service support — high-priority cards appear first with visual emphasis
- Priority card removal bug fixed
- Priority animation conflict with disappear animation fixed

### Harbor
- `priority` flag added to `Service` model, registration API and catalog
- Widget future direction documented in README

## [0.9.0] - 2026-03-08

Initial release.

### Core

- Service registry with static and ephemeral service support
- TTL-based leases for ephemeral services with automatic renewal
- Background GC thread to remove expired services
- Observable registry pattern — backend and catalog react to registry events via subscriptions

### Proxy backends

- Caddy backend via Admin API over unix socket
- Flask embedded proxy backend for development
- Pluggable backend architecture for future Traefik, nginx support

### API

- `POST /services` — register an ephemeral service
- `DELETE /services/<id>` — unregister a service
- `POST /services/<id>/renew` — renew a lease
- `GET /catalog` — list all public services
- `GET /catalog/icon/<id>` — retrieve a service icon
- `GET /catalog/stream` — SSE stream of live catalog updates (`registered`, `unregistered`, `expired`)

### Gangway

- Minimal SPA dashboard displaying public services in real time
- Light/dark theme following system preference
- Live updates via SSE — cards appear and disappear without polling
- Adaptive gangway watermark illustration

### Configuration

- `.route` files in `/etc/harbor/routes.d/` for static service declaration
- CLI arguments for backend, socket path, bind address and port
- `public: false` flag to hide services from the catalog

### Tests

- Unit tests for registry, Caddy backend, API blueprints and Flask proxy router
