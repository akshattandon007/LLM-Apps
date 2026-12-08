#!/usr/bin/env python3
"""Test full RAG query with LLM generation."""
import sys
sys.path.insert(0, "/tmp/labellens")
import os

from rag_engine import initialize_corpus, retrieve, generate_answer

# Use the same API key from environment
api_key = os.environ.get("OPENAI_API_KEY", "")
api_base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")

print(f"API Key configured: {'Yes' if api_key else 'No'}")
print(f"API Base: {api_base}")

count = initialize_corpus()
print(f"Corpus: {count} docs")

# Test 1: Ingredient query
query = "Is caseinate safe for someone with a milk allergy?"
context = retrieve(query)
print(f"\nQuery 1: {query}")
print(f"Retrieved {len(context)} documents")
answer = generate_answer(query, context)
print(f"Answer:\n{answer}\n")

# Test 2: Ingredient list analysis
from rag_engine import analyze_ingredient_list
ingredients = "water, sugar, caseinate, soy lecithin, natural flavors"
print(f"\nQuery 2: Analyze ingredient list: {ingredients}")
answer2 = analyze_ingredient_list(ingredients)
print(f"Answer:\n{answer2}\n")
