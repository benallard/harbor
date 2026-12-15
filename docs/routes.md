# Routes

Routes are declared as `.route` files in `/etc/harbor/routes.d/`.
Each file describes one service or sidecar.
Harbor watches this directory for changes and picks them up automatically without restarting.

---

## Kinds

Harbor supports three route kinds:

- `proxy` — reverse proxies requests to one or more upstreams
- `static` — serves files from a local directory
- `sidecar` — infrastructure service used by other services, never exposed via the ingress

---

## Common fields

These fields apply to all kinds:

| Field | Required | Description |
|---|---|---|
| `id` | yes | Unique identifier |
| `kind` | yes | `proxy`, `static`, or `sidecar` |
| `name` | no | Human-friendly display name |
| `source` | no | Set automatically by Harbor (`file` or `dynamic`) |

---

## Proxy routes

Reverse proxies requests to one or more upstreams.
The request path prefix is stripped before forwarding.
Standard forwarding headers are set automatically (`X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Prefix`, `X-Real-IP`, `Host`, `Forwarded`).

```yaml
id: grafana
name: Grafana
kind: proxy
prefix: /grafana
upstreams:
  - 127.0.0.1:3000
icon: /assets/grafana.png
```

| Field | Required | Description |
|---|---|---|
| `prefix` | yes | Path prefix to match |
| `upstreams` | yes | List of upstream addresses (`host:port`) |
| `public_paths` | no | Restrict proxying to specific sub-paths (relative to prefix) |
| `public` | no | Whether to include in the Gangway catalog (default: `true`) |
| `priority` | no | Display this service prominently in Gangway (default: `false`) |
| `icon` | no | URL or path to a service icon |
| `sidecars` | no | List of sidecar IDs required by this service |
| `transcoder` | no | gRPC-JSON transcoding config (see below) |
| `protocol` | no | Upstream protocol — `http2` for gRPC services (default: HTTP/1.1) |
| `strip_prefix` | no | Whether to strip the path prefix before forwarding (default: `true`) |

### The bare prefix

A browser resolves a page's relative links against the URL it opened.
On `/grafana`, a link to `style.css` points at `/style.css`, outside the service; on `/grafana/` it stays under the prefix.
So a `GET` or `HEAD` on the bare prefix is redirected (`308`) to the prefix with a slash, for the routes a browser opens:
public ones, static or with the prefix stripped, and without `public_paths`.
Other methods, hidden routes and APIs forwarded as-is (`strip_prefix: false`) are left alone, as is a prefix ending in `/`.
The query string is not carried over.

### Restricting public paths

Use `public_paths` to only expose specific sub-paths of a service.
Paths are relative to the prefix.

```yaml
id: harbor
name: Harbor
kind: proxy
prefix: /harbor
upstreams:
  - 127.0.0.1:8080
public_paths:
  - /catalog
  - /catalog/*
```

### gRPC services

Services that speak gRPC declare `protocol: http2` to tell the proxy to use HTTP/2 cleartext when connecting to the upstream.
Services that also need JSON transcoding declare a `transcoder` block.
Both require an Envoy backend with the matching features (`transcoder`, `authz`).

```yaml
id: myservice
name: My gRPC Service
kind: proxy
prefix: /api/myservice
protocol: http2
upstreams:
  - 127.0.0.1:9090
transcoder:
  proto_descriptor: /etc/harbor/proto/myservice.pb
  services:
    - myservice.v1.MyService
sidecars:
  - my-bff
```

Note that `strip_prefix` is managed automatically by Harbor when a service is delegated to a backend like Envoy — you do not need to set it manually in most cases.
It is available as an explicit override for unusual setups.

---

## Static routes

Serves files from a local directory.
The request path prefix is stripped before resolving the file path.

```yaml
id: docs
name: Documentation
kind: static
prefix: /docs
directory: /srv/docs
```

| Field | Required | Description |
|---|---|---|
| `prefix` | yes | Path prefix to match |
| `directory` | yes | Absolute path to the directory to serve |
| `public` | no | Whether to include in the Gangway catalog (default: `true`) |
| `icon` | no | URL or path to a service icon |
| `spa` | no | Serve `index.html` for unknown paths, for single-page applications (default: `false`) |

The served directory must be readable by the proxy process (e.g. the `caddy` user).
Avoid serving from `/tmp` — systemd's `PrivateTmp` makes it invisible to other processes.
Prefer `/srv/harbor/<service>/` or `/var/www/<service>/`.

### Single-page applications

A single-page application handles its routes in the browser.
A reload or a deep link on such a route (e.g. `/app/config`) asks for a file that does not exist.
With `spa: true`, Harbor serves the directory's `index.html` instead of returning 404.

```yaml
id: app
name: My App
kind: static
prefix: /app
directory: /srv/harbor/app
spa: true
```

The fallback only applies to paths without a file extension in their last segment.
A missing asset such as `/app/assets/index-old.js` still returns 404, rather than an HTML page the browser fails to run as a script.
A client-side route whose last segment contains a dot (e.g. `/app/user/john.doe`) is therefore not covered.

`index.html` is served with `Cache-Control: no-cache`, so browsers pick up a new deployment.
Other files keep their default caching.

The application must load its assets with relative or runtime-derived URLs to work under a prefix.

`spa` is supported by the Caddy and Flask backends.

---

## Sidecar routes

Infrastructure services used by other services.
Sidecars are never exposed via the ingress and never appear in the Gangway catalog.
They are registered directly with the backend that handles their abilities.

```yaml
id: my-bff
name: BFF Authentication
kind: sidecar
abilities:
  - authz
upstreams:
  - 127.0.0.1:9091
```

| Field | Required | Description |
|---|---|---|
| `upstreams` | yes | List of upstream addresses (`host:port`) |
| `abilities` | yes | List of capabilities this sidecar provides |
| `name` | no | Human-friendly display name |

A service references its sidecars by ID:

```yaml
id: myapi
kind: proxy
prefix: /api
upstreams:
  - 127.0.0.1:8080
sidecars:
  - my-bff
```

Harbor finds the backend that handles each sidecar's abilities and wires them together automatically.
See [Sidecars](sidecars.md) for the full picture.

---

## Ephemeral services

Services can also be registered dynamically via Harbor's internal API with a TTL lease.
See [Configuration](configuration.md) for the API reference.

---

## Overlapping prefixes

Routes may share a prefix, e.g. a frontend on a static route `/app` and its API on a proxy route `/app/api`.
The most specific prefix wins, regardless of the order in which the routes are loaded or registered.

---

## File naming

The filename has no effect on routing — only the `id` field matters.
Use descriptive names for clarity:

```
/etc/harbor/routes.d/
  grafana.route
  docs.route
  my-bff.route
```

---

## Hot reload

Harbor watches `/etc/harbor/routes.d/` for changes via filesystem events.
Adding, modifying or deleting a `.route` file takes effect immediately.
No restart needed.