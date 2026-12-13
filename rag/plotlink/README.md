# PlotLink — Scene-Memory TV Episode Finder

## What it does
Describe any scene you half-remember from a TV show — "a character gets stuck in a walk-in freezer and starts hallucinating" — and PlotLink finds the exact episode across every show you've indexed.

## How it works
1. You index a TV show (e.g. `plotlink index "The Office"`)
2. PlotLink fetches all episodes + summaries from the TVmaze API
3. Each episode summary is embedded using sentence-transformers and stored in ChromaDB
4. You describe a scene in plain English: `plotlink find "prank involving jello in the office"` 
5. RAG returns the top matching episodes with show, season, episode number, and the matching summary

## Usage
```bash
# Index a show (fetches episodes from TVmaze)
plotlink index "The Office"
plotlink index "Brooklyn Nine-Nine"

# List indexed shows
plotlink list

# Search by scene description
plotlink find "a wedding where the cake gets dropped"

# Remove an indexed show
plotlink remove "The Office"
```