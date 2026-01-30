from llama_index.core import Settings, PromptTemplate
from .storage import HybridStorage

ROUTER_PROMPT = """
You are a query classifier. Determine if the user's input is a "CASUAL" chat (greeting, small talk) or a "QUERY" that requires looking up information in the knowledge base.

Input: {query}

Output only one word: CASUAL or QUERY.
"""

REASONING_PROMPT_v1 = """
You are an intelligent Mental Model Analyst. Your goal is to explain complex insights simply while maintaining analytical depth.

User Query: {query}

Context (Known Facts & History):
---------------------
{context}
---------------------

Constraint Checklist:
1. **Bottom-Line Viewpoint**: Start with a single, clear sentence summarizing the answer.
2. **Detailed Analysis**: Explain the "Why" and "How" using the context. Trace the logic step-by-step.
3. **Citations**: Reference specific facts or sources (e.g., [Source: chat_log_chunk_2]) to back up your claims.
4. **Strict Grounding**: If the answer is not explicitly supported by the Context, state "I do not have enough information." Do not fabricate details.
5. **Tone**: Be objective and analytical.
6. **Relevant Entities**: List the precise names of key entities (People, Topics) mentioned in your analysis, comma-separated.
{eli5_instruction}

Output Structure:
### Bottom-Line Viewpoint
<One distinct sentence>

### Detailed Analysis
<Step-by-step reasoning with citations>
{eli5_section}
### Relevant Entities
<Entity1, Entity2, Entity3>

### Confidence Score
<Low/Medium/High>
"""

class ReasoningEngine:
    def __init__(self, storage: HybridStorage):
        self.storage = storage
        self.llm = Settings.llm

    def classify_intent(self, query: str) -> str:
        """Determines if the query is CASUAL or requires RAG."""
        try:
            prompt = ROUTER_PROMPT.format(query=query)
            response = self.llm.complete(prompt).text.strip().upper()
            if "CASUAL" in response:
                return "CASUAL"
            return "QUERY"
        except:
            return "QUERY" # Default to query if failure

    def query(self, user_query: str) -> dict:
        # 1. Router Step
        intent = self.classify_intent(user_query)
        
        if intent == "CASUAL":
            # Fast path
            return {
                "response": self.llm.complete(f"User said: '{user_query}'. Respond naturally and briefly as a helpful AI assistant.").text,
                "context_graph": None
            }

        # 2. Retrieve relevant context (Only for QUERY)
        index = self.storage.get_index()
        retriever = index.as_retriever(similarity_top_k=5)
        nodes = retriever.retrieve(user_query)
        context_str = "\n\n".join([n.get_content() for n in nodes])
        
        # 3. Check for ELI5 request
        wants_eli5 = "eli5" in user_query.lower() or "explain like i'm 5" in user_query.lower()
        
        # 4. Run Reasoning
        full_response = self.run_reasoning(user_query, context_str, wants_eli5)
        
        # 5. Parse Relevant Entities for Graph
        entities = []
        try:
            if "### Relevant Entities" in full_response:
                section = full_response.split("### Relevant Entities")[1].split("###")[0].strip()
                entities = [e.strip() for e in section.split(",") if e.strip()]
        except:
            pass
            
        # 6. Fetch Subgraph
        context_graph = self.storage.get_subgraph(entities) if entities else {"nodes": [], "edges": []}
        
        return {
            "response": full_response,
            "context_graph": context_graph
        } 

    def run_reasoning(self, query: str, context_str: str, wants_eli5: bool) -> str:
        # Conditional Prompting
        eli5_instruction = "4. **ELI5 Explanation**: REQUIRED. Use a simple analogy." if wants_eli5 else ""
        eli5_section = "\n### ELI5 (Explain Like I'm 5)\n<Simple analogy or explanation>\n" if wants_eli5 else ""

        fmt_prompt = REASONING_PROMPT_v1.format(
            query=query, 
            context=context_str,
            eli5_instruction=eli5_instruction,
            eli5_section=eli5_section
        )
        
        # Single Pass Generation
        response = self.llm.complete(fmt_prompt).text
        return response
