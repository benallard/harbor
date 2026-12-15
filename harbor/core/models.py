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

    def location_prefix(self) -> Optional[str]:
        """
        The prefix to put in front of the upstream's path-absolute redirects, if any.

        With the prefix stripped, the upstream doesn't know about it: its
        `Location: /index.html` would send the browser out of the service. Like
        nginx's `proxy_redirect`, such a Location gets the prefix back. One that
        already starts with the prefix (an upstream honouring
        `X-Forwarded-Prefix`) and absolute URLs are left alone.
        """
        if self.kind != "proxy" or not self.strip_prefix or not self.prefix:
            return None
        prefix = self.prefix.rstrip("/")
        return prefix or None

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
