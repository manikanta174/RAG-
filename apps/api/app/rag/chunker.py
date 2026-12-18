import re
from typing import List, Dict, Any

class TextChunk:
    def __init__(self, index: int, heading: str, content: str, metadata: Dict[str, Any]):
        self.index = index
        self.heading = heading
        self.content = content
        self.metadata = metadata

def split_heading_aware_chunks(
    text: str,
    base_metadata: Dict[str, Any],
    max_chunk_chars: int = 600,
    overlap_chars: int = 100
) -> List[TextChunk]:
    """
    Semantic and heading-aware chunker with sliding window overlap.
    Identifies Markdown headers and section delimiters.
    """
    lines = text.split("\n")
    sections = []
    current_heading = "General"
    current_lines = []

    for line in lines:
        stripped = line.strip()
        # Detect Markdown headers or uppercase rule headers
        if re.match(r"^#{1,4}\s+(.+)", stripped):
            if current_lines:
                sections.append((current_heading, "\n".join(current_lines)))
                current_lines = []
            current_heading = re.sub(r"^#{1,4}\s+", "", stripped)
        elif re.match(r"^[A-Z0-9_-]{3,15}\s*:\s*[A-Z\s]{4,}", stripped):
            if current_lines:
                sections.append((current_heading, "\n".join(current_lines)))
                current_lines = []
            current_heading = stripped[:60]
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_heading, "\n".join(current_lines)))

    chunks: List[TextChunk] = []
    chunk_idx = 0

    for heading, sec_text in sections:
        clean_text = sec_text.strip()
        if not clean_text:
            continue

        if len(clean_text) <= max_chunk_chars:
            meta = {**base_metadata, "heading": heading, "chunk_index": chunk_idx}
            chunks.append(TextChunk(index=chunk_idx, heading=heading, content=f"[{heading}] {clean_text}", metadata=meta))
            chunk_idx += 1
        else:
            # Overlapping window
            start = 0
            while start < len(clean_text):
                end = min(start + max_chunk_chars, len(clean_text))
                # Try to break on newline or space
                if end < len(clean_text):
                    last_space = clean_text.rfind(" ", start, end)
                    if last_space > start + (max_chunk_chars // 2):
                        end = last_space
                
                sub_content = clean_text[start:end].strip()
                if sub_content:
                    meta = {**base_metadata, "heading": heading, "chunk_index": chunk_idx}
                    chunks.append(TextChunk(
                        index=chunk_idx,
                        heading=heading,
                        content=f"[{heading}] {sub_content}",
                        metadata=meta
                    ))
                    chunk_idx += 1

                if end >= len(clean_text):
                    break
                start = end - overlap_chars

    return chunks
