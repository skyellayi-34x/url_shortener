# URL Shortener — Architecture Flow

FastAPI application with separate routers and services. Each service runs request logic on a thread pool and reads or writes file-backed **cache** and **database** stores.

## Component overview

```mermaid
flowchart TB
    Client([Client])

    subgraph API["FastAPI (url_shortener.app)"]
        direction TB
        HR[Health Router<br/>GET /health]
        SR[Shorten Router<br/>POST /shorten]
        RR[Redirect Router<br/>GET /url_shortener/{hashcode}]
        MR[Metadata Router<br/>GET /url_shortener/{hashcode}/metadata]
    end

    subgraph Services["Services (thread pool)"]
        direction TB
        HS[Health — inline]
        SS[Shorten Service]
        RS[Redirect Service]
        MS[Metadata Service]
    end

    subgraph Storage["File-backed storage"]
        direction LR
        Cache[(Cache<br/>cache/)]
        DB[(Database<br/>database/)]
    end

    Client --> HR & SR & RR & MR

    HR --> HS

    SR --> SS
    RR --> RS
    MR --> MS

    SS --> DB
    SS --> Cache

    RS --> Cache
    RS --> DB

    MS --> DB
```

## Request flows

### Create short URL — `POST /shorten`

```mermaid
sequenceDiagram
    actor Client
    participant Router as Shorten Router
    participant Service as Shorten Service
    participant Pool as Request Thread Pool
    participant DB as Database Store
    participant IO as IO Thread Pool
    participant Cache as Cache Store

    Client->>Router: POST /shorten { url, custom_url? }
    Router->>Service: shorten_url()
    Service->>Pool: run_in_thread(_shorten_url_impl)
    Pool->>DB: create_mapping() / get_metadata()
    Note over DB: creation lock prevents hashcode races
    DB->>IO: parallel writes
    par Write database
        IO->>DB: by_hash/ + by_url/ JSON files
    and Write cache
        IO->>Cache: {hashcode}.json
    end
    DB-->>Pool: ShortUrlMetadata
    Pool-->>Service: ShortenSuccess
    Service-->>Router: short_url, creation_time
    Router-->>Client: 200 JSON
```

### Redirect — `GET /url_shortener/{hashcode}`

```mermaid
sequenceDiagram
    actor Client
    participant Router as Redirect Router
    participant Service as Redirect Service
    participant Pool as Request Thread Pool
    participant Cache as Cache Store
    participant DB as Database Store

    Client->>Router: GET /url_shortener/{hashcode}
    Router->>Service: resolve_long_url()
    Service->>Pool: run_in_thread(_resolve)
    Pool->>Cache: read(hashcode)
    alt entry found and not expired
        Cache-->>Pool: long URL
        Pool->>DB: increment_access_count()
        Pool-->>Service: long URL
        Service-->>Router: long URL
        Router-->>Client: 302 redirect
    else missing or expired
        Cache-->>Pool: None
        Note over Cache,DB: expired entries purged from cache + database
        Pool-->>Service: None
        Router-->>Client: 404
    end
```

### Metadata — `GET /url_shortener/{hashcode}/metadata`

```mermaid
sequenceDiagram
    actor Client
    participant Router as Metadata Router
    participant Service as Metadata Service
    participant Pool as Request Thread Pool
    participant DB as Database Store

    Client->>Router: GET /url_shortener/{hashcode}/metadata
    Router->>Service: get_short_url_metadata()
    Service->>Pool: run_in_thread(get_metadata)
    Pool->>DB: read by_hash/{hashcode}.json
    alt found and not expired
        DB-->>Pool: created_at, access_count, ...
        Pool-->>Service: ShortUrlMetadata
        Service-->>Router: creation_time, access_count
        Router-->>Client: 200 JSON
    else missing or expired
        DB-->>Pool: None
        Router-->>Client: 404
    end
```

### Health check — `GET /health`

```mermaid
flowchart LR
    Client([Client]) --> Router[Health Router]
    Router --> Response["{ status: ok }"]
    Router -.->|no storage access| Response
```

## Storage access by service

| Service   | Cache                         | Database                                      |
|-----------|-------------------------------|-----------------------------------------------|
| Shorten   | Write (on create, parallel)   | Read + write (source of truth, metadata)      |
| Redirect  | Read (lookup only)            | Write (increment `access_count` on hit)       |
| Metadata  | —                             | Read (`creation_time`, `access_count`)        |
| Health    | —                             | —                                             |

## Storage layout

```mermaid
flowchart LR
    subgraph Database["database/ (source of truth)"]
        BH["by_hash/{hashcode}.json"]
        BU["by_url/{sha256(url)}.json"]
    end

    subgraph Cache["cache/ (redirect fast path)"]
        CF["{hashcode}.json"]
    end

    BH --- Record["Record fields:<br/>hashcode, url, created_at,<br/>access_count, expires_at"]
    CF --- Record
```

## Concurrency

```mermaid
flowchart TB
    subgraph RequestPool["Request thread pool (max 8)"]
        R1[Shorten / Redirect / Metadata handlers]
    end

    subgraph IOPool["IO thread pool (max 8)"]
        I1[Parallel database + cache writes on create]
    end

    Lock[Creation lock — RLock]

    R1 --> Lock
    R1 --> IOPool
```

- **Request pool** — all service entry points run through `run_in_thread()` so FastAPI workers stay non-blocking.
- **IO pool** — `save_mapping()` writes database and cache files in parallel.
- **Creation lock** — serializes hashcode creation and access-count updates to avoid races.

## TTL and expiry

Short URLs expire after **5 minutes** (`URL_SHORTENER_TTL_SECONDS`, default 300). Expired entries are deleted on read from cache or database, and hashcodes become reusable.
