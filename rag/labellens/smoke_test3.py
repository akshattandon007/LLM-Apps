#!/usr/bin/env python3
"""Test full RAG pipeline with LLM generation using OpenRouter."""
import os
import sys

# Source credentials from the Hermes .env file
env_path = "/data/profiles/chief/.env"
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                val = val.strip().strip('"').strip("'")
                if key in ("OPENROUTER_API_KEY", "OPENAI_API_KEY"):
                    os.environ[key] = val

sys.path.insert(0, "/tmp/labellens")
from config import Config
from rag_engine import initialize_corpus, retrieve, generate_answer

print(f"LLM_API_KEY configured: {bool(Config.LLM_API_KEY)}")
print(f"LLM_API_BASE: {Config.LLM_API_BASE}")
print(f"LLM_MODEL: {Config.LLM_MODEL}")

count = initialize_corpus()
print(f"Corpus: {count} docs")

# Test 1: Ingredient query
query = "Is caseinate safe for someone with a milk allergy?"
context = retrieve(query)
print(f"\nQuery: {query}")
print(f"Retrieved {len(context)} documents")

answer = generate_answer(query, context)
print(f"Answer:\n{answer}\n")

# Test 2: Ingredient list analysis
from rag_engine import analyze_ingredient_list
ingredients = "water, sugar, caseinate, soy lecithin, natural flavors"
print(f"\nQuery: Analyze: {ingredients}")
answer2 = analyze_ingredient_list(ingredients)
print(f"Answer:\n{answer2}\n")
