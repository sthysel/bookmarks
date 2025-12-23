# Using Local LLMs to Organize Bookmarks

Guide to using local language models for intelligent bookmark organization.

## Quick Start

### 1. Install Ollama

```bash
# Linux/macOS
curl -fsSL https://ollama.com/install.sh | sh

# Or download from https://ollama.com
```

### 2. Pull a Model

**Recommended models:**

```bash
# Fast, lightweight (2GB RAM)
ollama pull llama3.2:3b

# Better quality (4GB RAM)
ollama pull mistral:7b

# Best for structured tasks (4GB RAM)
ollama pull qwen2.5:7b

# Large, high quality (8GB RAM)
ollama pull llama3.1:8b
```

### 3. Run the Organizer

```bash
# Test with first 10 bookmarks
bookmarks organize ~/bookmarks.org --limit 10

# Suggest tags for all bookmarks
bookmarks organize ~/bookmarks.org --task suggest-tags

# Suggest categories
bookmarks organize ~/bookmarks.org --task suggest-categories

# Generate summaries
bookmarks organize ~/bookmarks.org --task summarize

# Do everything (takes longer)
bookmarks organize ~/bookmarks.org --task all --limit 50
```

## Use Cases

### 1. Tag Suggestion

**Problem:** Your 5,299 bookmarks need better tags.

**Solution:**
```bash
bookmarks organize ~/bookmarks.org \
    --task suggest-tags \
    --model qwen2.5:7b \
    -o suggested_tags.json
```

The LLM analyzes each bookmark's title and URL to suggest relevant tags.

**Example:**
```
Title: "Python Type Checking with mypy"
URL: https://mypy.readthedocs.io/
Suggested: python, typing, static-analysis, documentation, tools
```

### 2. Category Organization

**Problem:** Bookmarks are scattered, need logical grouping.

**Solution:**
```bash
bookmarks organize ~/bookmarks.org \
    --task suggest-categories \
    --model mistral:7b
```

The LLM suggests high-level categories for each bookmark.

**Example:**
```
Title: "Kubernetes Documentation"
Category: "Container Orchestration"

Title: "React Hooks Tutorial"
Category: "Frontend Development"
```

### 3. Duplicate Detection

**Problem:** Many duplicate or similar bookmarks.

**Solution:** Create a custom script that uses embeddings:

```python
# Use Ollama's embedding API
ollama pull nomic-embed-text

# Generate embeddings for all bookmarks
# Find similar ones with cosine similarity
```

### 4. Bookmark Summaries

**Problem:** Can't remember what each bookmark is about.

**Solution:**
```bash
bookmarks organize ~/bookmarks.org \
    --task summarize \
    --limit 100
```

Adds one-line summaries to help you remember why you saved it.

## Advanced: Custom Prompts

Edit `organize_with_llm.py` to customize prompts for your workflow:

```python
def suggest_tags(title: str, url: str, model: str) -> List[str]:
    prompt = f"""As a librarian organizing technical bookmarks:

Title: {title}
URL: {url}

Suggest 3-5 specific, searchable tags. Focus on:
- Technology/language (python, rust, javascript)
- Purpose (tutorial, documentation, tool)
- Domain (devops, frontend, database)

Output only comma-separated tags.
Tags:"""

    # ... rest of function
```

## Model Recommendations

| Task           | Recommended Model  | Why                       |
|----------------|--------------------|---------------------------|
| Tag suggestion | `qwen2.5:7b`       | Best at structured output |
| Categorization | `mistral:7b`       | Good reasoning            |
| Summaries      | `llama3.1:8b`      | Best text generation      |
| Fast testing   | `llama3.2:3b`      | Lightweight, fast         |
| Embeddings     | `nomic-embed-text` | For similarity search     |

## Performance

Processing 5,299 bookmarks:

| Model       | Speed    | Quality | RAM |
|-------------|----------|---------|-----|
| llama3.2:3b | ~2/sec   | Good    | 2GB |
| mistral:7b  | ~1/sec   | Better  | 4GB |
| llama3.1:8b | ~0.5/sec | Best    | 8GB |

**Tip:** Use `--limit 10` for testing, then run overnight for full processing.

## Integration with Spacemacs

### Apply Suggested Tags

```python
# Script to apply LLM-suggested tags back to org file
import json
import re

with open('suggested_tags.json') as f:
    suggestions = json.load(f)

with open('bookmarks.org') as f:
    content = f.read()

for suggestion in suggestions:
    url = suggestion['url']
    new_tags = ':' + ':'.join(suggestion['suggested_tags']) + ':'

    # Find bookmark and update tags
    # (regex to find and replace tag line)
```

### Manual Review Workflow

1. Generate suggestions: `organize_with_llm.py`
2. Review JSON output
3. Open `bookmarks.org` in Spacemacs
4. Use `SPC m :` to manually add approved tags
5. Refine with `SPC m w` to refile

## Alternative Tools

### 1. llama.cpp (No Ollama Required)

```bash
# Download model
wget https://huggingface.co/...

# Run inference
./llama.cpp -m model.gguf -p "Suggest tags for bookmark..."
```

### 2. GPT4All (GUI)

- Download: https://gpt4all.io
- Drag bookmarks.json
- Ask: "Categorize these bookmarks"

### 3. LocalAI (API Compatible)

```bash
docker run -p 8080:8080 localai/localai

# Use OpenAI-compatible API
curl http://localhost:8080/v1/chat/completions \
  -d '{"model": "gpt-3.5-turbo", "messages": [...]}'
```

### 4. Semantic Search with txtai

```python
from txtai.embeddings import Embeddings

# Index bookmarks
embeddings = Embeddings()
embeddings.index([(i, bookmark['title']) for i, bookmark in enumerate(bookmarks)])

# Search
results = embeddings.search("python tutorials", 10)
```

## Cost Comparison

| Solution | Cost | Privacy | Speed |
|----------|------|---------|-------|
| Ollama (local) | Free | 100% private | Fast* |
| OpenAI API | ~$0.001/bookmark | Sends data | Fastest |
| Claude API | ~$0.003/bookmark | Sends data | Fast |
| Local only | Free | 100% private | Depends on HW |

*With good GPU

## Tips

1. **Start small**: Test with `--limit 10` first
2. **Use batching**: Process 100 at a time, review results
3. **Combine approaches**: LLM suggests, you refine in Spacemacs
4. **Keep it simple**: Don't over-engineer, basic tags work well
5. **Iterate**: Run monthly to re-tag new bookmarks

## Example Workflow

```bash
# 1. Convert Firefox bookmarks
bookmarks convert -o ~/bookmarks.org

# 2. Deduplicate
bookmarks deduplicate ~/bookmarks.org -o ~/bookmarks/clean.org

# 3. Generate tag suggestions
bookmarks organize ~/bookmarks/clean.org \
    --task suggest-tags \
    --limit 100 \
    -o tags_batch1.json

# 4. Review in Emacs
emacs tags_batch1.json

# 5. Apply approved tags manually in Spacemacs
emacs ~/bookmarks/clean.org
# SPC m : to add tags

# 6. Commit changes
cd ~/bookmarks
git add clean.org
git commit -m "Added LLM-suggested tags (batch 1)"
```

## Future Enhancements

Ideas for extending the organizer:

- [ ] RAG system: Query bookmarks with semantic search
- [ ] Dead link checker: Use LLM to suggest alternatives
- [ ] Related bookmarks: Find connections between bookmarks
- [ ] Auto-categories: Use clustering on embeddings
- [ ] Bookmark recommendations: "You might also like..."
- [ ] Export to various formats (HTML, Markdown, Notion)

## Resources

- [Ollama Documentation](https://github.com/ollama/ollama)
- [llama.cpp](https://github.com/ggerganov/llama.cpp)
- [txtai](https://github.com/neuml/txtai)
- [GPT4All](https://gpt4all.io)
