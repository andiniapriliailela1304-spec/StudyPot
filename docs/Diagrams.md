# Diagram StudySpot

## Arsitektur Berlapis
```mermaid
flowchart TD
  P[Presentation Layer - FastAPI Routes] --> B[Business Logic - Services]
  B --> I[Repository Interfaces]
  I -. implemented by .-> D[Data Access - SQLAlchemy Repositories]
  D --> DB[(PostgreSQL StudySpot_db)]
  P --> S[Request / Response Schemas - Pydantic]
  B --> AI[AI Evaluator Interface]
  AI --> MOCK[Mock Evaluator / Local Fallback]
```

## Use Case
```mermaid
flowchart LR
  M((Mahasiswa)) --> A([Registrasi / Login])
  M --> B([Lihat tempat dan rekomendasi])
  M --> C([Check-in QR / perpanjang / check-out])
  M --> D([Lihat riwayat])
  M --> E([Monitoring kursi])
  X((Admin)) --> A
  X --> F([Kelola tempat, kursi, kriteria, skor])
  X --> G([Cetak QR kursi])
  X --> H([Lihat audit log dan laporan])
```

## ERD
```mermaid
erDiagram
  users ||--o{ study_checkins : melakukan
  users |o--o{ audit_logs : tercatat
  study_places ||--o{ seats : memiliki
  seats ||--o{ study_checkins : dipakai
  study_checkins ||--o{ checkin_extensions : diperpanjang
  study_places ||--o{ place_scores : dinilai
  criteria ||--o{ place_scores : mengukur
  users { int id PK
    string name
    string email UK
    string password_hash
    string role }
  study_places { int id PK
    string name
    text address
    string category
    int total_seats
    string verification_status
    bool is_active }
  seats { int id PK
    int place_id FK
    string seat_number
    string qr_token UK
    string status }
  study_checkins { int id PK
    int user_id FK
    int seat_id FK
    datetime checkin_time
    datetime expires_at
    datetime checkout_time
    string status }
  checkin_extensions { int id PK
    int checkin_id FK
    datetime old_expiry
    datetime new_expiry }
  criteria { int id PK
    string name
    float weight
    string type }
  place_scores { int id PK
    int place_id FK
    int criteria_id FK
    float score }
  audit_logs { int id PK
    int user_id FK
    string activity
    text description
    datetime created_at }
```

## Class Diagram
```mermaid
classDiagram
  class ILogTracker { <<interface>> +record_log(entry) +get_frequency_by_status() }
  class MemoryLogTracker { -_frequency_by_status Counter -_endpoints_by_status defaultdict -_unique_ips set }
  ILogTracker <|.. MemoryLogTracker
  class IAIEvaluator { <<interface>> +evaluate(place, criteria) PlaceEvaluation }
  IAIEvaluator <|.. MockAIEvaluator
  IAIEvaluator <|.. LocalFallbackEvaluator
  class PlaceEvaluation { +preference_score +grading GradingSummary +is_fallback }
  class GradingSummary { +grade +similarity_score +notes }
  PlaceEvaluation *-- GradingSummary
  IAIEvaluator ..> PlaceEvaluation
  class IAuditReportGenerator { <<interface>> +generate(logs) }
  IAuditReportGenerator <|.. ActivitySummaryReportGenerator
  IAuditReportGenerator <|.. ActivityTimelineReportGenerator
  class UserRepositoryInterface { <<interface>> +get_by_email(email) +get_by_id(id) +create_user() +record_login() }
  class PlaceRepositoryInterface { <<interface>> +get_all() +get_by_id(id) +create() +update() +delete() }
  class SeatRepositoryInterface { <<interface>> +get_seat_by_id(id) +get_seats_by_place(id) +add() +delete() }
  class CheckinRepositoryInterface { <<interface>> +get_active_for_user(id) +get_expired(now) +commit() }
  class CriteriaRepositoryInterface { <<interface>> +get_all() +create() +update() +delete() }
  class ScoreRepositoryInterface { <<interface>> +get_score() +get_scores_for_place() +add() +delete() }
  class SAWRepositoryInterface { <<interface>> +get_active_verified_places() +get_criteria() +get_scores() }
  class AuditRepositoryInterface { <<interface>> +get_all() +get_by_user(id) +get_request_logs() +create() }
  class SQLAlchemyUserRepository
  class SQLAlchemyPlaceRepository
  class SQLAlchemySeatRepository
  class SQLAlchemyCheckinRepository
  class SQLAlchemyCriteriaRepository
  class SQLAlchemyScoreRepository
  class SQLAlchemySAWRepository
  class SQLAlchemyAuditRepository
  UserRepositoryInterface <|.. SQLAlchemyUserRepository
  PlaceRepositoryInterface <|.. SQLAlchemyPlaceRepository
  SeatRepositoryInterface <|.. SQLAlchemySeatRepository
  CheckinRepositoryInterface <|.. SQLAlchemyCheckinRepository
  CriteriaRepositoryInterface <|.. SQLAlchemyCriteriaRepository
  ScoreRepositoryInterface <|.. SQLAlchemyScoreRepository
  SAWRepositoryInterface <|.. SQLAlchemySAWRepository
  AuditRepositoryInterface <|.. SQLAlchemyAuditRepository
  class AuditReportService { +generate_report() }
  AuditReportService --> AuditRepositoryInterface
  AuditReportService --> IAuditReportGenerator
  class UserService <<module>>
  class PlaceService <<module>>
  class CheckinService <<module>>
  class CriteriaService <<module>>
  class ScoreService <<module>>
  class SAWService <<module>>
  UserService --> UserRepositoryInterface
  PlaceService --> PlaceRepositoryInterface
  CheckinService --> CheckinRepositoryInterface
  CriteriaService --> CriteriaRepositoryInterface
  ScoreService --> ScoreRepositoryInterface
  SAWService --> SAWRepositoryInterface
```

## Penerapan SOLID
| Prinsip | Bukti di kode |
|---|---|
| SRP | route, service, repository, dan report generator terpisah |
| OCP | generator atau evaluator baru ditambah tanpa mengubah pemanggil |
| LSP | semua evaluator mengembalikan `PlaceEvaluation` |
| ISP | interface repository, generator, evaluator, dan tracker terpisah |
| DIP | Service pengguna, tempat, kursi, check-in, kriteria, skor, SAW, dan audit bergantung pada interface repository; implementasi SQLAlchemy berada di data access |
