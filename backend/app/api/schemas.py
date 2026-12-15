from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import DocumentStatus, MessageRole, UserRole


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=150)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: UserRole
    is_active: bool


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    name: str
    age: int | None = None
    gender: str | None = None
    occupation: str | None = None
    state: str | None = None
    annual_income: int | None = None
    category: str | None = None
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, max_length=32)
    occupation: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    annual_income: int | None = Field(default=None, ge=0)
    category: str | None = Field(default=None, max_length=50)


class SchemeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    ministry: str | None = None
    level: str
    state: str | None = None
    eligible_categories: list[str]
    eligible_occupations: list[str]
    max_income: int | None = None
    min_age: int | None = None
    max_age: int | None = None
    official_url: str | None = None
    is_active: bool


class SchemeListResponse(BaseModel):
    items: list[SchemeResponse]
    total: int
    page: int
    limit: int


class ChatSessionCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class CitationResponse(BaseModel):
    index: int
    chunk_id: str
    scheme_title: str | None = None
    document_id: str
    filename: str
    page_number: int
    section_title: str | None = None
    snippet: str
    relevance_score: float | None = None


class ChatMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    use_profile_filters: bool = True


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    role: MessageRole
    content: str
    citations: list[CitationResponse] = Field(default_factory=list)
    created_at: datetime


class EligibilityRecommendRequest(BaseModel):
    override_profile: ProfileUpdateRequest | None = None


class SchemeRecommendationItem(BaseModel):
    scheme: SchemeResponse
    match_score: float
    eligibility_reasons: list[str]
    missing_criteria: list[str]


class EligibilityRecommendResponse(BaseModel):
    recommendations: list[SchemeRecommendationItem]


class DailyChatPoint(BaseModel):
    date: str
    count: int


class PopularSchemePoint(BaseModel):
    scheme_id: str
    title: str
    interactions: int


class AnalyticsOverviewResponse(BaseModel):
    days: int
    total_chats: int
    total_eligibility_checks: int
    avg_search_latency_ms: float
    daily_chats: list[DailyChatPoint]
    popular_schemes: list[PopularSchemePoint]


class SchemeCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    slug: str | None = Field(default=None, max_length=180)
    ministry: str | None = Field(default=None, max_length=200)
    level: str = Field(default="central", pattern="^(central|state)$")
    state: str | None = Field(default=None, max_length=100)
    eligible_categories: list[str] = Field(default_factory=list)
    eligible_occupations: list[str] = Field(default_factory=list)
    eligible_genders: list[str] = Field(default_factory=list)
    max_income: int | None = Field(default=None, ge=0)
    min_age: int | None = Field(default=None, ge=0, le=120)
    max_age: int | None = Field(default=None, ge=0, le=120)
    official_url: AnyHttpUrl | None = None


class SchemeUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=300)
    ministry: str | None = Field(default=None, max_length=200)
    level: str | None = Field(default=None, pattern="^(central|state)$")
    state: str | None = Field(default=None, max_length=100)
    eligible_categories: list[str] | None = None
    eligible_occupations: list[str] | None = None
    max_income: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scheme_id: uuid.UUID
    filename: str
    file_size_bytes: int
    page_count: int | None = None
    chunk_count: int
    embedding_model: str | None = None
    status: DocumentStatus
    error_message: str | None = None
    indexed_at: datetime | None = None
    created_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    limit: int


class EmbeddingsStatusResponse(BaseModel):
    collection_points: int
    queue_depth: int
    pending_docs: int
    processing_docs: int
    indexed_docs: int
    failed_docs: int
