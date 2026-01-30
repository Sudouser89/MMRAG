from llama_index.core import Settings, PromptTemplate
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core.program import LLMTextCompletionProgram
from .schema import MentalModelExtraction
import os
from dotenv import load_dotenv

load_dotenv()

# Setup LlamaIndex Settings
Settings.llm = Ollama(
    model=os.getenv("LLM_MODEL", "llama3"), 
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    request_timeout=300.0,
    temperature=0.1   # Low temperature for strict factual answers
)
Settings.embed_model = OllamaEmbedding(
    model_name=os.getenv("EMBEDDING_MODEL", "nomic-embed-text"),
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
)

EXTRACTION_PROMPT_STR = """
You are an expert analyst building a mental model of a person based on their chat history.
Analyze the following conversation chunk and extract:
1. Valid Facts (Explicit statements/claims).
2. Inferences (Probabilistic conclusions about beliefs/preferences).
3. Entities (People, topics).
4. Relationships between entities.

Conversation:
---------------------
{text}
---------------------

Output the result as a valid JSON object matching the MentalModelExtraction schema.
Ensure to cite specific parts of the text for facts.
"""

class MentalModelExtractor:
    def __init__(self):
        self.program = LLMTextCompletionProgram.from_defaults(
            output_cls=MentalModelExtraction,
            prompt_template_str=EXTRACTION_PROMPT_STR,
            llm=Settings.llm,
            verbose=True
        )

    def extract(self, text_chunk: str) -> MentalModelExtraction:
        """
        Runs the LLM extraction on a single chunk.
        """
        try:
            return self.program(text=text_chunk)
        except Exception as e:
            print(f"Extraction failed: {e}")
            # Return empty or handle error
            return MentalModelExtraction(entities=[], relationships=[], facts=[], inferences=[])
