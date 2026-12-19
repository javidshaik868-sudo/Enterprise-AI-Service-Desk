from pydantic import BaseModel, Field, field_validator


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    source: str = Field(min_length=1, max_length=1000)
    content: str = Field(min_length=1, max_length=100000)

    @field_validator("title", "source", "content", mode="before")
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class KnowledgeDocumentResponse(BaseModel):
    id: int
    title: str
    source: str
    chunk_count: int


class KnowledgeSource(BaseModel):
    document_id: int
    title: str
    source: str
    chunk_index: int
    content: str


class KnowledgeSearchResponse(BaseModel):
    results: list[KnowledgeSource]
