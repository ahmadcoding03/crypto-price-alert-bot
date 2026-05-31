import requests
import time

COINGECKO_BASE = "https://api.coingecko.com/api/v3"

_cache = {}
_cache_time = {}

def _fetch_prices(coin_ids):
    url = f"{COINGECKO_BASE}/simple/price"
    params = {"ids": ",".join(coin_ids), "vs_currencies": "usd"}
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[CoinGecko] Error fetching prices: {e}")
        return {}

def get_prices(coin_ids, force=False):
    now = time.time()
    needed = []
    for cid in coin_ids:
        if force or cid not in _cache or (now - _cache_time.get(cid, 0)) > 60:
            needed.append(cid)
    if needed:
        data = _fetch_prices(needed)
        for cid, info in data.items():
            if "usd" in info:
                _cache[cid] = info["usd"]
                _cache_time[cid] = now
    result = {}
    for cid in coin_ids:
        if cid in _cache:
            result[cid] = _cache[cid]
    return result

def search_coin(query):
    url = f"{COINGECKO_BASE}/search"
    try:
        resp = requests.get(url, params={"query": query}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        coins = data.get("coins", [])
        if coins:
            c = coins[0]
            return {"id": c["id"], "name": c["name"], "symbol": c["symbol"]}
    except Exception as e:
        print(f"[CoinGecko] Search error: {e}")
    return None

def get_top_coins(limit=50):
    url = f"{COINGECKO_BASE}/coins/markets"
    params = {"vs_currency": "usd", "order": "market_cap_desc", "per_page": limit, "page": 1}
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return [{"id": c["id"], "name": c["name"], "symbol": c["symbol"].upper()} for c in resp.json()]
    except Exception as e:
        print(f"[CoinGecko] Top coins error: {e}")
        return []
