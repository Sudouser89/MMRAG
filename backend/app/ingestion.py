import re
from typing import List, Dict
from datetime import datetime

class ChatProcessor:
    def __init__(self, user_name: str = "User", system_name: str = "System"):
        self.user_name = user_name
        self.system_name = system_name

    def normalize_log(self, raw_text: str) -> str:
        """
        Cleans raw chat logs.
        - Removes timestamps.
        - Normalizes speaker names to YOU/OTHER concept.
        """
        # Common timestamp patterns (e.g., [12:00:00], 2023-01-01 12:00)
        # This is a basic regex, can be expanded.
        cleaned = re.sub(r'\[\d{2}:\d{2}:\d{2}\]', '', raw_text)
        cleaned = re.sub(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', '', cleaned)
        
        # Simple/Naive normalization (dependent on known names, would need config)
        # For now, we return the cleaned lines.
        return cleaned.strip()

    def chunk_by_topic(self, text: str, max_tokens: int = 1000) -> List[str]:
        """
        Splits conversation into chunks. 
        Ideally this uses semantic similarity, but starting with a sliding window 
        or line-based chunking for MVP.
        
        TODO: Implement true semantic chunking using LlamaIndex NodeParsers.
        """
        lines = text.split('\n')
        chunks = []
        current_chunk = []
        current_length = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Rough token estimate (char / 4)
            line_len = len(line) // 4
            
            if current_length + line_len > max_tokens:
                chunks.append("\n".join(current_chunk))
                current_chunk = [line]
                current_length = line_len
            else:
                current_chunk.append(line)
                current_length += line_len
                
        if current_chunk:
            chunks.append("\n".join(current_chunk))
            
        return chunks

if __name__ == "__main__":
    # Test
    sample = """[10:00:00] Alice: Hey, how are you?
    [10:01:00] Bob: I'm good, thinking about the project.
    [10:02:00] Alice: The structured data project?
    [10:05:00] Bob: Yeah, I think we need a graph database."""
    
    processor = ChatProcessor()
    norm = processor.normalize_log(sample)
    print("Normalized:\n", norm)
    chunks = processor.chunk_by_topic(norm)
    print("Chunk:", chunks)
