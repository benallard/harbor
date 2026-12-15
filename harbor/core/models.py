from dataclasses import dataclass
from typing import Optional, List


@dataclass
class Transcoder:
    proto_descriptor: str
    services: List[str]


@dataclass
class Service:
    id: str
    kind: str  # "proxy", "static", "sidecar"
    prefix: Optional[str] = None  # for "proxy" and "static" services
    upstreams: Optional[List[str]] = None
    directory: Optional[str] = None
    source: str = "file"
    public: bool = True
    public_paths: Optional[List[str]] = None
    name: Optional[str] = None
    icon: Optional[str] = None
    priority: bool = False
    transcoder: Optional[Transcoder] = None
    sidecars: Optional[List[str]] = None  # list of sidecar ids
    abilities: List[str] = None  # for sidecars
    protocol: Optional[str] = (
        None  # "http2" for gRPC upstreams, None defaults to http/1.1
    )
    strip_prefix: bool = True
    spa: bool = False  # for "static" services: fall back to index.html

    def redirects_bare_prefix(self) -> bool:
        """
        Whether a GET on the bare prefix is redirected to the prefix with a slash.

        With the prefix stripped, `/app` reaches the same page as `/app/`, but the
        browser resolves the page's relative links (`style.css`, `api/`) against
        `/` instead of `/app/`. Only for the services a browser opens: public,
        static or with the prefix stripped, not restricted to some paths. Never
        for an API forwarded as-is (`strip_prefix: false`).
        """
        if self.kind not in ("proxy", "static"):
            return False
        if not self.public or not self.prefix or self.prefix.endswith("/"):
            return False
        if self.kind == "static":
            return True
        return self.strip_prefix and not self.public_paths

    def from_dict(data: dict, source: str) -> "Service":
        return Service(
            id=data["id"],
            kind=data["kind"],
            prefix=data.get("prefix"),
            upstreams=data.get("upstreams"),
            directory=data.get("directory"),
            source=source,
            public=data.get("public", True),
            public_paths=data.get("public_paths"),
            name=data.get("name"),
            icon=data.get("icon"),
            priority=data.get("priority", False),
            transcoder=(
                Transcoder(**data.get("transcoder")) if data.get("transcoder") else None
            ),
            sidecars=data.get("sidecars"),
            abilities=data.get("abilities"),
            protocol=data.get("protocol"),
            strip_prefix=data.get("strip_prefix", True),
            spa=data.get("spa", False),
        )


@dataclass
class Lease:
    service_id: str
    token: str
    ttl: int
    expires_at: float
