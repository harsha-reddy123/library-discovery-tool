import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple

BASE_URL = "https://library-comparision-tool-production.up.railway.app/api/admin/data/load"

HEADERS = {}

LIBRARIES_CONFIG: Dict[str, Dict[str, object]] = {
    "NPM": {
        "queries": [
            "react", "vue", "angular", "express", "lodash", "axios",
            "webpack", "jest", "redux", "material-ui", "typescript",
        ],
        "pages": 5,
        "limit": -1,
    },
    "Maven": {
        "queries": [
            "spring-boot", "hibernate", "junit", "jackson", "guava",
        ],
        "pages": 4,
        "limit": -1,
    },
    "PyPI": {
        "queries": [
            "django", "flask", "requests", "pandas", "numpy", "pytest",
        ],
        "pages": 5,
        "limit": -1,
    },
}

MAX_WORKERS = 4
PER_TASK_DELAY_SEC = 0.5

def load_libraries_bulk(platform: str, query: str, pages: int, limit: int) -> Dict:
    params = {
        "query": query,
        "platform": platform,
        "pages": pages,
    }
    if limit is not None and limit >= 0:
        params["limit"] = limit

    try:
        response = requests.post(
            BASE_URL,
            params=params,
            headers=HEADERS,
            timeout=120,
        )

        if response.status_code == 200:
            data = response.json()
            return {
                "success": data.get("success", False),
                "platform": data.get("platform", platform),
                "query": data.get("query", query),
                "pagesLoaded": data.get("pagesLoaded", pages),
                "limit": data.get("limit", limit),
                "libraries_loaded": data.get("librariesLoaded", 0),
            }
        else:
            return {
                "success": False,
                "platform": platform,
                "query": query,
                "error": f"HTTP {response.status_code}: {response.text[:200]}",
            }
    except Exception as e:
        return {
            "success": False,
            "platform": platform,
            "query": query,
            "error": str(e),
        }


def build_tasks() -> List[Tuple[str, str, int, int]]:
    tasks: List[Tuple[str, str, int, int]] = []
    for platform, config in LIBRARIES_CONFIG.items():
        pages = int(config.get("pages", 1))
        limit = config.get("limit", -1)
        for query in config.get("queries", []):
            tasks.append((platform, query, pages, limit))
    return tasks


def load_all_libraries_fast(
    max_workers: int = MAX_WORKERS,
    per_task_delay: float = PER_TASK_DELAY_SEC,
):
    print("🚀 Fast Bulk Library Loading via /api/admin/data/load")
    tasks = build_tasks()
    print(f"📋 Total tasks: {len(tasks)}")
    print(f"⚙️  Workers: {max_workers}, delay: {per_task_delay}s\n")

    results = []
    total_loaded = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {
            executor.submit(load_libraries_bulk, platform, query, pages, limit): (platform, query)
            for (platform, query, pages, limit) in tasks
        }

        for i, future in enumerate(as_completed(future_to_task), start=1):
            platform, query = future_to_task[future]
            try:
                result = future.result()
                results.append(result)

                if result.get("success"):
                    loaded = result.get("libraries_loaded", 0)
                    total_loaded += loaded
                    print(f"✅ [{i}/{len(tasks)}] {platform}/{query}: {loaded} libraries")
                else:
                    failed += 1
                    print(
                        f"❌ [{i}/{len(tasks)}] {platform}/{query}: "
                        f"{result.get('error', 'Unknown error')}"
                    )
            except Exception as e:
                failed += 1
                print(f"❌ [{i}/{len(tasks)}] {platform}/{query}: Exception - {e}")

            time.sleep(per_task_delay)

    print("\n" + "=" * 60)
    print("🎉 LOADING COMPLETE")
    print("=" * 60)
    print(f"✅ Total libraries loaded: {total_loaded}")
    print(f"❌ Failed tasks: {failed}/{len(tasks)}")
    success_rate = (len(tasks) - failed) / len(tasks) * 100 if tasks else 0.0
    print(f"📊 Success rate: {success_rate:.1f}%")

    return results


if __name__ == "__main__":
    load_all_libraries_fast()
