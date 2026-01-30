from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from enum import Enum

class ConfidenceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class EntityType(str, Enum):
    PERSON = "person"
    TOPIC = "topic"
    EVENT = "event"
    CONCEPT = "concept"
    ORGANIZATION = "organization"
    COMPANY = "company" # Handle LLM preference for this term
    LOCATION = "location"
    PRODUCT = "product"
    OTHER = "other"  # Fallback

class Entity(BaseModel):
    """A node in the mental model graph."""
    name: str = Field(..., description="Unique name of the entity")
    type: EntityType = Field(..., description="Type of the entity")
    description: Optional[str] = Field(None, description="Brief description")

class Relationship(BaseModel):
    """Edge between entities."""
    source: str = Field(..., description="Name of source entity")
    target: str = Field(..., description="Name of target entity")
    relation: str = Field(..., description="Type of relationship (e.g., 'dislikes', 'believes')")
    attributes: dict = Field(default_factory=dict, description="Edge attributes")

class Fact(BaseModel):
    """Explicit statement derived from text."""
    content: str = Field(..., description="The factual statement")
    entities: List[str] = Field(..., description="Entities involved")
    source_chunk_id: str = Field(..., description="Reference to the chat chunk")
    confidence: ConfidenceLevel = Field(default=ConfidenceLevel.HIGH)

class Inference(BaseModel):
    """Probabilistic conclusion derived from facts."""
    content: str = Field(..., description="The inferred statement")
    supporting_facts: List[str] = Field(..., description="IDs or contents of supporting facts")
    confidence: ConfidenceLevel = Field(..., description="Degree of certainty")
    reasoning: str = Field(..., description="Explanation of the inference path")

class MentalModelExtraction(BaseModel):
    """Container for a batch extraction."""
    entities: List[Entity]
    relationships: List[Relationship]
    facts: List[Fact]
    inferences: List[Inference]
