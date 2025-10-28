import asyncio
import json
import uuid
import time
import random
from datetime import datetime, timedelta
from pathlib import Path

import httpx
from sqlalchemy.dialects.postgresql import insert

from app.db.session import async_session
from app.db.models import Event


# ============================================================================
# BENCHMARK CONFIGURATION
# ============================================================================

BENCHMARK_CONFIG = {
    "total_events": 100_000,
    "unique_users": 1_000,
    "event_types": ["purchase", "view", "click", "add_to_cart", "checkout"],
    "date_range_days": 30,
    "batch_size": 1_000,
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def generate_events(count: int) -> list[dict]:
    """Генерує тестові події."""
    events = []
    base_date = datetime.now() - timedelta(days=BENCHMARK_CONFIG["date_range_days"])
    
    for i in range(count):
        user_id = random.randint(1, BENCHMARK_CONFIG["unique_users"])
        event_type = random.choice(BENCHMARK_CONFIG["event_types"])
        occurred_at = base_date + timedelta(
            seconds=random.randint(0, 86400 * BENCHMARK_CONFIG["date_range_days"])
        )
        
        events.append({
            "event_id": uuid.uuid4(),
            "occurred_at": occurred_at,
            "user_id": user_id,
            "event_type": event_type,
            "properties": {
                "country": random.choice(["UA", "US", "DE", "FR", "GB"]),
                "platform": random.choice(["web", "mobile", "ios", "android"]),
                "session_id": str(uuid.uuid4()),
                "revenue": round(random.uniform(10, 500), 2) if event_type == "purchase" else None,
            }
        })
    
    return events


async def ingest_events_via_api(events: list[dict], api_url: str = "http://localhost:8000") -> tuple[float, int]:
    """
    Заливає події через API та повертає (час, кількість успішних).
    """
    start_time = time.time()
    successful = 0
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Залишаємо батчами по 1000 подій
        for batch_idx in range(0, len(events), BENCHMARK_CONFIG["batch_size"]):
            batch = events[batch_idx:batch_idx + BENCHMARK_CONFIG["batch_size"]]
            
            # Преобразуємо UUID та datetime для JSON
            batch_json = [
                {
                    **e,
                    "event_id": str(e["event_id"]),
                    "occurred_at": e["occurred_at"].isoformat(),
                }
                for e in batch
            ]
            
            try:
                response = await client.post(
                    f"{api_url}/api/events/",
                    json=batch_json
                )
                if response.status_code in [200, 201]:
                    successful += len(batch)
                    print(f"  ✓ Ingested batch {batch_idx // BENCHMARK_CONFIG['batch_size'] + 1} ({len(batch)} events)")
                else:
                    print(f"⚠️ Batch {batch_idx // BENCHMARK_CONFIG['batch_size']} failed: {response.status_code}")
            except Exception as e:
                print(f"❌ Error ingesting batch {batch_idx // BENCHMARK_CONFIG['batch_size']}: {e}")
    
    elapsed = time.time() - start_time
    return elapsed, successful


async def ingest_events_direct_db(events: list[dict]) -> tuple[float, int]:
    """
    Заливає прямо в БД (без API) для порівняння.
    """
    start_time = time.time()
    
    async with async_session() as db:
        for batch_idx in range(0, len(events), BENCHMARK_CONFIG["batch_size"]):
            batch = events[batch_idx:batch_idx + BENCHMARK_CONFIG["batch_size"]]
            
            for event in batch:
                stmt = (
                    insert(Event)
                    .values(**event)
                    .on_conflict_do_nothing(index_elements=["event_id"])
                )
                await db.execute(stmt)
            
            await db.commit()
            print(f"  ✓ Ingested batch {batch_idx // BENCHMARK_CONFIG['batch_size'] + 1} ({len(batch)} events)")
    
    elapsed = time.time() - start_time
    return elapsed, len(events)


async def query_dau_via_api(api_url: str = "http://localhost:8000") -> tuple[float, dict]:
    """
    Запитує DAU через API та замірює час.
    """
    start_time = time.time()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=BENCHMARK_CONFIG["date_range_days"])
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(
                f"{api_url}/api/stats/dau",
                params={
                    "from": start_date.isoformat(),
                    "to": end_date.isoformat(),
                }
            )
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                return elapsed, {
                    "status": "success",
                    "days": len(data),
                    "avg_dau": sum(d["dau"] for d in data) / len(data) if data else 0,
                    "max_dau": max((d["dau"] for d in data), default=0),
                    "min_dau": min((d["dau"] for d in data), default=0),
                }
            else:
                return elapsed, {"status": "error", "code": response.status_code}
        except Exception as e:
            elapsed = time.time() - start_time
            return elapsed, {"status": "error", "message": str(e)}


async def query_top_events_via_api(api_url: str = "http://localhost:8000") -> tuple[float, dict]:
    """
    Запитує топ подій через API та замірює час.
    """
    start_time = time.time()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=BENCHMARK_CONFIG["date_range_days"])
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(
                f"{api_url}/api/stats/top-events",
                params={
                    "from": start_date.isoformat(),
                    "to": end_date.isoformat(),
                    "limit": 5,
                }
            )
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                return elapsed, {
                    "status": "success",
                    "events": data,
                    "total_count": sum(d["count"] for d in data),
                }
            else:
                return elapsed, {"status": "error", "code": response.status_code}
        except Exception as e:
            elapsed = time.time() - start_time
            return elapsed, {"status": "error", "message": str(e)}


# ============================================================================
# MAIN BENCHMARK
# ============================================================================


async def run_benchmark():
    """
    Головна функція бенчмарку.
    """
    print("\n" + "=" * 80)
    print("🚀 RoboMate Performance Benchmark".center(80))
    print("=" * 80)
    print(f"\n📊 Configuration:")
    print(f"  • Total events: {BENCHMARK_CONFIG['total_events']:,}")
    print(f"  • Unique users: {BENCHMARK_CONFIG['unique_users']:,}")
    print(f"  • Date range: {BENCHMARK_CONFIG['date_range_days']} days")
    print(f"  • Event types: {', '.join(BENCHMARK_CONFIG['event_types'])}")
    print(f"  • Batch size: {BENCHMARK_CONFIG['batch_size']:,}")
    
    # ========================================================================
    # PHASE 1: GENERATE EVENTS
    # ========================================================================
    print(f"\n📝 PHASE 1: Generating {BENCHMARK_CONFIG['total_events']:,} events...")
    gen_start = time.time()
    events = generate_events(BENCHMARK_CONFIG["total_events"])
    gen_time = time.time() - gen_start
    print(f"  ✓ Generated in {gen_time:.2f}s ({BENCHMARK_CONFIG['total_events'] / gen_time:,.0f} events/sec)")
    
    # ========================================================================
    # PHASE 2: DIRECT DB INGESTION (BASELINE)
    # ========================================================================
    print(f"\n💾 PHASE 2: Direct DB Ingestion (baseline)...")
    print(f"  Inserting via SQLAlchemy (batches of {BENCHMARK_CONFIG['batch_size']:,})...")
    db_ingest_time, db_count = await ingest_events_direct_db(events)
    print(f"  ✓ Completed in {db_ingest_time:.2f}s ({db_count / db_ingest_time:,.0f} events/sec)")
    
    # ========================================================================
    # PHASE 3: API INGESTION
    # ========================================================================
    print(f"\n🌐 PHASE 3: API Ingestion (via HTTP)...")
    print(f"  Inserting via POST /api/events (batches of {BENCHMARK_CONFIG['batch_size']:,})...")
    try:
        api_ingest_time, api_count = await ingest_events_via_api(events)
        print(f"  ✓ Completed in {api_ingest_time:.2f}s ({api_count / api_ingest_time:,.0f} events/sec)")
        api_overhead = ((api_ingest_time - db_ingest_time) / db_ingest_time) * 100
        print(f"  ⚠️ API overhead: {api_overhead:+.1f}% vs direct DB")
    except Exception as e:
        print(f"  ❌ API ingestion failed: {e}")
        api_ingest_time = None
    
    # ========================================================================
    # PHASE 4: QUERY - DAU STATISTICS
    # ========================================================================
    print(f"\n📈 PHASE 4: Query - DAU Statistics...")
    dau_queries = []
    for i in range(3):  # 3 повторення для середнього
        elapsed, result = await query_dau_via_api()
        dau_queries.append(elapsed)
        print(f"  Query {i+1}: {elapsed:.3f}s - {result}")
    
    avg_dau_time = sum(dau_queries) / len(dau_queries)
    print(f"  Average DAU query time: {avg_dau_time:.3f}s")
    
    # ========================================================================
    # PHASE 5: QUERY - TOP EVENTS
    # ========================================================================
    print(f"\n📊 PHASE 5: Query - Top Events...")
    top_events_queries = []
    for i in range(3):
        elapsed, result = await query_top_events_via_api()
        top_events_queries.append(elapsed)
        print(f"  Query {i+1}: {elapsed:.3f}s - {result}")
    
    avg_top_events_time = sum(top_events_queries) / len(top_events_queries)
    print(f"  Average top events query time: {avg_top_events_time:.3f}s")
    
    # ========================================================================
    # RESULTS SUMMARY
    # ========================================================================
    print("\n" + "=" * 80)
    print("📊 BENCHMARK RESULTS SUMMARY".center(80))
    print("=" * 80)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "configuration": BENCHMARK_CONFIG,
        "results": {
            "event_generation": {
                "duration_sec": round(gen_time, 3),
                "events_per_sec": round(BENCHMARK_CONFIG['total_events'] / gen_time, 0),
            },
            "ingestion": {
                "direct_db": {
                    "duration_sec": round(db_ingest_time, 3),
                    "events_per_sec": round(db_count / db_ingest_time, 0),
                },
                "via_api": {
                    "duration_sec": round(api_ingest_time, 3) if api_ingest_time else None,
                    "events_per_sec": round(api_count / api_ingest_time, 0) if api_ingest_time else None,
                    "overhead_percent": round(api_overhead, 1) if api_ingest_time else None,
                } if api_ingest_time else None,
            },
            "queries": {
                "dau": {
                    "avg_time_ms": round(avg_dau_time * 1000, 1),
                    "min_time_ms": round(min(dau_queries) * 1000, 1),
                    "max_time_ms": round(max(dau_queries) * 1000, 1),
                },
                "top_events": {
                    "avg_time_ms": round(avg_top_events_time * 1000, 1),
                    "min_time_ms": round(min(top_events_queries) * 1000, 1),
                    "max_time_ms": round(max(top_events_queries) * 1000, 1),
                },
            },
        },
    }
    
    # Print summary table
    print(f"\n{'Metric':<35} {'Value':<20} {'Unit':<15}")
    print("-" * 70)
    print(f"{'Event Generation':<35} {gen_time:<20.2f} {'seconds':<15}")
    print(f"{'Direct DB Ingestion':<35} {db_ingest_time:<20.2f} {'seconds':<15}")
    print(f"{'  → Throughput':<35} {db_count / db_ingest_time:<20,.0f} {'events/sec':<15}")
    if api_ingest_time:
        print(f"{'API Ingestion':<35} {api_ingest_time:<20.2f} {'seconds':<15}")
        print(f"{'  → Throughput':<35} {api_count / api_ingest_time:<20,.0f} {'events/sec':<15}")
        print(f"{'  → API Overhead':<35} {api_overhead:<20.1f} {'%':<15}")
    print(f"{'DAU Query (avg)':<35} {avg_dau_time*1000:<20.1f} {'ms':<15}")
    print(f"{'Top Events Query (avg)':<35} {avg_top_events_time*1000:<20.1f} {'ms':<15}")
    
    # Save results to JSON
    results_file = Path(__file__).parent.parent / "benchmark_results.json"
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\n✅ Results saved to {results_file}")
    
    return results


if __name__ == "__main__":
    asyncio.run(run_benchmark())
