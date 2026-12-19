# URL Shortener — Project Context & Development Handover

**Purpose:** This document is the source of truth for continuing development of the URL Shortener project. Read it before suggesting changes or continuing implementation.

---

## 1. Project Overview

**Project:** URL Shortener  
**Language:** Python  
**Backend framework:** FastAPI  
**Database:** PostgreSQL  
**ORM:** SQLAlchemy

### Main goal

Build a production-oriented URL Shortener, starting with a functional MVP and gradually introducing scalable architecture, caching, analytics, authentication, testing, and deployment.

### Proposed technology stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| Password hashing | Argon2 or bcrypt |
| Caching | Redis |
| Background jobs | Celery |
| Migrations | Alembic |
| Testing | Pytest |
| Containerization | Docker |
| Reverse proxy | Nginx |
| Monitoring | Prometheus, Grafana |

Not all technologies have been implemented. They are part of the proposed roadmap.

---

## 2. Existing Project Structure

The user already has this structure:

```text
url_shortner/
│
├── app/
│   ├── routes/
│   │
│   ├── auth.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   └── utils.py
│
├── us/
├── README.md
└── requirements.txt
```

Important:
- `routes/` exists but is currently empty.
- `auth.py` exists directly inside `app/`.
- Do not assume authentication has been implemented.
- Do not restructure the project unnecessarily.
- Inspect existing files before recommending structural changes.

---

## 3. System Design Concepts Discussed

These concepts have been discussed in lessons. Discussion does not mean implementation is complete.

### 3.1 URL lookup

Use SQL SELECT to retrieve an original URL using its short code.

### 3.2 Duplicate URLs

We discussed whether submitting the same original URL twice should reuse a short code or generate a new one.

The recommendation was to generate separate short codes when appropriate, especially to support user-specific analytics, expiration, and access control.

Final implementation policy is not yet confirmed.

### 3.3 Base62 encoding

Alphabet:

```python
CHARSET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
```

Base62 converts numeric IDs into compact alphanumeric codes.

Approximate combinations:

| Length | Combinations |
|---|---:|
| 3 | 238,328 |
| 4 | 14.7 million |
| 5 | 916 million |
| 6 | 56.8 billion |
| 7 | 3.52 trillion |
| 8 | 218 trillion |

Conversion algorithm:
1. Divide the number by 62.
2. Collect the remainder.
3. Continue with integer division.
4. Map remainders to the Base62 alphabet.
5. Reverse the collected characters.

The user's implementation was reviewed, but the final corrected implementation has not yet been confirmed.

Important edge cases:
- Zero should return `"0"`.
- Negative values should raise `ValueError`.
- Reverse the collected characters.

### 3.4 Database-generated IDs and race conditions

PostgreSQL sequences/identity columns should generate unique IDs.

Never generate IDs by reading the latest ID and adding one, because concurrent requests can produce race conditions.

### 3.5 Short-code uniqueness

`short_code` must be globally unique.

Reason: redirect requests identify the resource through its short code, not through a user ID.

SQLAlchemy:

```python
short_code = Column(String, unique=True, nullable=False)
```

PostgreSQL UNIQUE constraints enforce this rule and create a unique index.

### 3.6 Indexing

Indexes improve lookup performance.

A UNIQUE constraint already creates a unique index, so a duplicate index on the same column is unnecessary.

### 3.7 Expiration

A nullable expiration timestamp represents a URL that does not expire.

- `NULL`: no expiration configured.
- Timestamp: URL expires at that time.

### 3.8 Redirect behavior

Decision: use HTTP 302 Found for active URLs.

Reason:
- Destination may change.
- Redirect requests can be observed.
- Avoid treating the redirect as permanently cached like a 301.

Planned response behavior:

| Condition | HTTP response |
|---|---|
| Active URL | 302 Found |
| Unknown short code | 404 Not Found |
| Deactivated URL | 410 Gone |
| Permanently expired URL | 410 Gone |

### 3.9 User deletion

Decision: retain URL records when a user account is deleted, but deactivate the URLs.

Required database behavior:

```python
ForeignKey("users.id", ondelete="SET NULL")
```

And:

```python
user_id = Column(Integer, nullable=True)
```

The application must deactivate the user's URLs before deleting the user.

### 3.10 Click analytics

Decision: retain detailed click records for 90 days while preserving the lifetime click count.

Proposed hybrid design:

- `urls.click_count`: lifetime total.
- `url_clicks`: individual click events retained for 90 days.

Older click records may be deleted after the retention period without changing the lifetime count.

If historical daily analytics are needed beyond 90 days, introduce an aggregated analytics table.

Atomic click increments should eventually use SQL:

```sql
UPDATE urls
SET click_count = click_count + 1
WHERE id = ...;
```

Avoid reading the counter into Python, incrementing it, and saving it back because concurrent requests can lose increments.

---

## 4. Database Design

Three models are planned.

### 4.1 Users

| Column | Type | Constraint |
|---|---|---|
| id | Integer | Primary key |
| username | String | Unique, not null |
| password_hash | String | Not null |
| created_at | Timestamp | Server default now() |

Never store plaintext passwords.

### 4.2 Urls

| Column | Type | Constraint |
|---|---|---|
| id | Integer | Primary key |
| original_url | Text | Not null |
| short_code | String | Globally unique, not null |
| user_id | Integer | Nullable foreign key to users.id |
| created_at | Timestamp | Server default now() |
| last_clicked_at | Timestamp | Nullable |
| is_active | Boolean | Not null, default true |
| expiration_date | Timestamp | Nullable |
| click_count | Integer | Not null, default 0 |

### 4.3 UrlClick

Planned model:

| Column | Type | Constraint |
|---|---|---|
| id | Integer | Primary key |
| url_id | Integer | Foreign key to urls.id |
| clicked_at | Timestamp | Server default now() |
| referrer | String | Nullable |
| user_agent | String | Nullable |

The table is currently named `clicks` in the user's code. Consider using `url_clicks` for clarity.

IP address collection has not been finalized. Consider privacy and retention before implementing it.

---

## 5. Latest Code Shared by the User

The user most recently shared this code:

```python
from database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.sql.sqltypes import TIMESTAMP
from sqlalchemy.sql.expression import Text, text
from sqlalchemy.orm import relationship


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, nullable=False)
    username = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text('now()')
    )


class Urls(Base):
    __tablename__ = "urls"

    id = Column(Integer, nullable=False, primary_key=True)
    original_url = Column(Text, nullable=False)
    short_code = Column(String, unique=True, nullable=False)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False
    )
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text('now()')
    )
    last_clicked_at = Column(
        TIMESTAMP(timezone=True),
        nullable=True
    )

    is_active = Column(
        Boolean,
        nullable=False,
        server_default=text("true")
    )
    expiration_date = Column(TIMESTAMP(timezone=True), nullable=True)


class Url_Click(Base):
    __tablename__ = "clicks"

    id = Column(Integer, nullable=False, primary_key=True)
    url_id = Column(
        Integer,
        ForeignKey(Urls.id, ondelete="CASCADE"),
        nullable=False
    )
    clicked_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text('now()')
    )
    referrer = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
```

---

## 6. Code Review Status

The following corrections have been identified:

| Item | Status |
|---|---|
| Import Text from sqlalchemy instead of sqlalchemy.sql.expression | Pending correction |
| Change user_id nullable=False to nullable=True | Pending correction |
| Keep last_clicked_at nullable without a default | Correct in latest code |
| Use server_default=text("true") for is_active | Correct in latest code |
| Add click_count to Urls | Pending |
| Rename Url_Click to UrlClick | Pending |
| Consider renaming clicks table to url_clicks | Pending |
| Define Users ↔ Urls ORM relationships | Pending |
| Define Urls ↔ UrlClick ORM relationships | Pending |
| Review foreign-key deletion behavior | Pending |

Important: The latest code is not yet finalized. Do not claim the models or database are complete.

---

## 7. ForeignKey vs relationship()

This concept has been explained but the user is still learning it.

- `ForeignKey`: database-level reference and referential-integrity constraint.
- `relationship()`: SQLAlchemy ORM-level navigation between Python objects.

Planned relationships:

```python
class Users(Base):
    urls = relationship("Urls", back_populates="user")


class Urls(Base):
    user = relationship("Users", back_populates="urls")
    clicks = relationship("UrlClick", back_populates="url")


class UrlClick(Base):
    url = relationship("Urls", back_populates="clicks")
```

The user has not implemented these relationships yet.

---

## 8. Implementation Roadmap

### Phase 1 — Database Foundation

- [ ] Finalize Users model.
- [ ] Finalize Urls model.
- [ ] Implement UrlClick model.
- [ ] Add SQLAlchemy relationships.
- [ ] Configure PostgreSQL connection.
- [ ] Configure SQLAlchemy session management.
- [ ] Initialize and verify FastAPI database connectivity.
- [ ] Create tables.
- [ ] Verify constraints and foreign keys.
- [ ] Test account deletion behavior.

### Phase 2 — Core Utilities

- [ ] Finish Base62 encoding.
- [ ] Test zero and negative input.
- [ ] Test Base62 boundary cases.
- [ ] Implement short-code generation.
- [ ] Handle uniqueness conflicts.
- [ ] Implement URL validation.
- [ ] Implement expiration handling.

### Phase 3 — URL APIs

- [ ] Create short URL endpoint.
- [ ] Retrieve URL details.
- [ ] Implement redirect endpoint.
- [ ] Implement 404 and 410 responses.
- [ ] Implement 302 redirects.
- [ ] Implement URL update.
- [ ] Implement URL deactivation/deletion.
- [ ] Restrict URL management to the owner.

### Phase 4 — Authentication

- [ ] User registration.
- [ ] Password hashing.
- [ ] Login.
- [ ] JWT generation.
- [ ] JWT validation.
- [ ] Protect user-specific endpoints.
- [ ] Test authorization.

### Phase 5 — Analytics

- [ ] Record click events.
- [ ] Increment click_count atomically.
- [ ] Update last_clicked_at.
- [ ] Capture referrer and user-agent.
- [ ] Implement analytics endpoints.
- [ ] Implement 90-day retention policy.
- [ ] Test concurrent clicks.

### Phase 6 — Testing and Reliability

- [ ] Unit tests.
- [ ] API integration tests.
- [ ] Test uniqueness constraints.
- [ ] Test expiry and deactivation.
- [ ] Test account deletion.
- [ ] Test concurrent requests.
- [ ] Add structured logging.
- [ ] Review database query performance.

### Phase 7 — Scaling and Deployment

- [ ] Redis caching.
- [ ] Cache invalidation.
- [ ] Rate limiting.
- [ ] Alembic migrations.
- [ ] Dockerfile.
- [ ] Docker Compose.
- [ ] Nginx reverse proxy.
- [ ] Prometheus metrics.
- [ ] Grafana dashboards.
- [ ] Deployment.
- [ ] Backup and recovery documentation.

---

## 9. Current Progress — Exact Starting Point

We are currently in:

**Phase 1 — Database Foundation**

The latest activity was reviewing SQLAlchemy models.

The user correctly understood that:
- ForeignKey connects table columns and enforces database integrity.
- relationship() enables navigation between related ORM objects.

The last question asked was:

If we execute:

```python
user = db.query(Users).first()
```

What does `user.urls` return?

Options:
- A. The user's ID.
- B. All URL objects associated with that user.
- C. Only the number of URLs.

The user has not answered this question yet.

The next step is to continue teaching this concept, then ask the user to implement the SQLAlchemy relationships.

---

## 10. Instructions for the AI Mentor

Act as a backend engineering mentor, not a code generator.

Follow this teaching process:

1. Explain the concept.
2. Explain why it is needed.
3. Discuss design trade-offs.
4. Ask the user to implement it.
5. Review the user's actual code.
6. Identify errors and explain why they are errors.
7. Give hints before providing complete code.
8. Move to the next topic only after the current topic is understood.

Additional rules:

- Ask one question at a time.
- Keep explanations concise but technically accurate.
- Do not dump complete implementations unless explicitly requested.
- Do not mark a task complete without evidence from the user's code or tests.
- Do not invent files, endpoints, test results, or implementation progress.
- Inspect the user's current code before recommending modifications.
- Preserve the existing project structure unless a change is justified.
- Clearly distinguish confirmed decisions, recommendations, and unresolved decisions.
- Explain engineering trade-offs rather than merely giving answers.

**Most important:** Use this document as the project handover context. If something is unclear or implementation status is unknown, ask the user or inspect the relevant code instead of guessing.
