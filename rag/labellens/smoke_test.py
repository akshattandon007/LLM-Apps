#!/usr/bin/env python3
"""Quick smoke test for the RAG pipeline."""
import sys
sys.path.insert(0, "/tmp/labellens")

from rag_engine import initialize_corpus, retrieve

count = initialize_corpus(force=True)
print(f"Corpus built: {count} documents")

results = retrieve("Is caseinate safe for milk allergy?")
print(f"Retrieved {len(results)} docs for query")
for r in results:
    meta = r["metadata"]
    print(f"  [{meta.get('allergen', meta.get('ingredient', '?'))}] dist={r['distance']:.4f}")

# Test a product lookup
from data_sources import search_off_products, extract_ingredients
products = search_off_products("peanut butter")
print(f"\nOpen Food Facts search returned {len(products)} products")
if products:
    info = extract_ingredients(products[0])
    print(f"  First product: {info['product_name']}")
    print(f"  Ingredients: {info['ingredients_text'][:100]}...")
