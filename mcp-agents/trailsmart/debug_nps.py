"""Debug NPS search for yellowstone."""

import asyncio

from src.nps import NPSClient


async def main():
    async with NPSClient() as client:
        parks = await client.search_parks(query="yellowstone", limit=5)
        print(f"Found {len(parks)} parks")
        for p in parks:
            print(f"  {p.park_code}: {p.full_name}")
        print()
        # Try a broader search
        parks2 = await client.search_parks(query="yellow stone", limit=5)
        print(f"Found {len(parks2)} parks for 'yellow stone'")
        for p in parks2:
            print(f"  {p.park_code}: {p.full_name}")


asyncio.run(main())
