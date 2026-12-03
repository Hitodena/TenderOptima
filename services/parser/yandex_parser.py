"""
Yandex Search API v2 — async web search via Api-Key auth.
No service account files, no JWT, no IAM token exchange.
"""

import asyncio
import base64
import math
import os
import xml.etree.ElementTree as ET

import aiohttp
from dotenv import load_dotenv
from loguru import logger

# main.py calls load_dotenv() only after importing this module.
load_dotenv()

API_URL_POST = "https://searchapi.api.cloud.yandex.net/v2/web/searchAsync"
# synchronous search: the answer comes in the same call. Yandex runs
# deferred (async) queries only from 0 to 6 at night (support, 2026-12-03),
# so the daytime searches go here; YANDEX_SEARCH_MODE=async brings back
# the old way.
API_URL_SYNC = "https://searchapi.api.cloud.yandex.net/v2/web/search"
SEARCH_MODE = os.getenv("YANDEX_SEARCH_MODE", "sync").strip().lower()
API_URL_GET = "https://operation.api.cloud.yandex.net/operations/{}"

POLL_INTERVAL = int(os.getenv("YANDEX_POLL_INTERVAL", "5"))  # seconds
MAX_RETRIES = int(os.getenv("YANDEX_MAX_RETRIES", "5"))
RETRY_DELAY = int(os.getenv("YANDEX_RETRY_DELAY", "10"))  # seconds
REQUEST_TIMEOUT = 60  # seconds per HTTP call
POLL_TIMEOUT = 30  # seconds per poll call


class YandexSearchError(Exception):
    """Raised when Yandex Search API fails after retries on the first page."""


# statuses where another attempt cannot help (key, rights, billing)
_NO_RETRY_STATUSES = {400, 401, 402, 403, 404}


def _backoff(attempt: int) -> int:
    """429: 30 s, then 60 s (at least the configured delay).

    Capped so five attempts fit in the search task's time limit (400 s).
    """
    return max(RETRY_DELAY, min(60, 30 * 2 ** (attempt - 1)))


def _remember(failure: dict | None, status: int | None, body: str) -> None:
    if failure is not None:
        failure["status"] = status
        failure["body"] = " ".join((body or "").split())[:300]


def describe_failure(failure: dict) -> str:
    """«status=429 Too many requests …» for the admin error log."""
    if not failure:
        return ""
    status = failure.get("status")
    head = f"status={status}" if status is not None else "no response"
    return f"{head}: {failure.get('body', '')}".strip()


def _auth_headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }


async def post_search(
    session: aiohttp.ClientSession,
    api_key: str,
    query: str,
    page: int,
    folder_id: str,
    groups_on_page: int,
    docs_in_group: int,
    region_id: int = 149,
    search_type: str = "SEARCH_TYPE_BE",
    failure: dict | None = None,
    url: str = API_URL_POST,
) -> dict | None:
    """
    Send a Yandex search: the async operation (``API_URL_POST``, the answer
    holds the operation id) or the synchronous one (``API_URL_SYNC``, the
    answer holds ``rawData``). Returns the answer JSON, or None on failure.
    ``failure`` gets the last refusal (status and text) for the admin.
    """
    body = {
        "query": {
            "searchType": search_type,
            "queryText": query,
            "familyMode": "FAMILY_MODE_NONE",
            "page": str(page),
        },
        "sortSpec": {
            "sortMode": "SORT_MODE_BY_RELEVANCE",
            "sortOrder": "SORT_ORDER_DESC",
        },
        "groupSpec": {
            "groupMode": "GROUP_MODE_DEEP",
            "groupsOnPage": str(groups_on_page),
            "docsInGroup": str(docs_in_group),
        },
        "maxPassages": "5",
        "region": str(region_id),
        "l10N": "LOCALIZATION_RU",
        "folderId": folder_id,
        "responseFormat": "FORMAT_XML",
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.debug(
                "POST search",
                attempt=attempt,
                page=page,
                query=query,
            )
            async with session.post(
                url,
                json=body,
                headers=_auth_headers(api_key),
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                raw = await resp.text()
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    logger.info(
                        "Search answered",
                        op_id=data.get("id", ""),
                        page=page,
                        sync=url == API_URL_SYNC,
                    )
                    return data
                logger.warning(
                    "POST failed",
                    status=resp.status,
                    page=page,
                    body=raw[:300],
                )
                _remember(failure, resp.status, raw)
                if resp.status in _NO_RETRY_STATUSES:
                    break  # a wrong key or no money: retrying changes nothing
                if resp.status == 429 and attempt < MAX_RETRIES:
                    # too many requests: back off instead of hammering
                    await asyncio.sleep(_backoff(attempt))
                    continue
        except TimeoutError:
            logger.warning(
                "POST timeout",
                attempt=attempt,
                page=page,
            )
            _remember(failure, None, "timeout")
        except aiohttp.ClientError as exc:
            logger.error(
                "POST client error",
                attempt=attempt,
                page=page,
                error=exc,
            )
            _remember(failure, None, f"network: {exc}")
        except Exception:
            logger.exception(
                "POST unexpected error",
                attempt=attempt,
                page=page,
            )

        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY)

    logger.error(
        "POST gave up after retries",
        max_retries=MAX_RETRIES,
        page=page,
    )
    return None


async def poll_search(
    session: aiohttp.ClientSession,
    api_key: str,
    op_id: str,
) -> dict | None:
    """
    Poll until operation is done. Returns the full operation JSON or None.
    """
    url = API_URL_GET.format(op_id)

    for attempt in range(1, MAX_RETRIES + 1):
        await asyncio.sleep(POLL_INTERVAL)
        try:
            logger.debug(
                "Poll operation",
                attempt=attempt,
                op_id=op_id,
            )
            async with session.get(
                url,
                headers=_auth_headers(api_key),
                timeout=aiohttp.ClientTimeout(total=POLL_TIMEOUT),
            ) as resp:
                if resp.status != 200:
                    raw = await resp.text()
                    logger.warning(
                        "Poll non-200",
                        status=resp.status,
                        op_id=op_id,
                        body=raw[:300],
                    )
                else:
                    data = await resp.json(content_type=None)
                    if data.get("done"):
                        logger.info("Operation complete", op_id=op_id)
                        return data
                    logger.debug(
                        "Operation not done yet",
                        op_id=op_id,
                        attempt=attempt,
                    )
        except TimeoutError:
            logger.warning(
                "Poll timeout",
                op_id=op_id,
                attempt=attempt,
            )
        except aiohttp.ClientError as exc:
            logger.error(
                "Poll client error",
                op_id=op_id,
                attempt=attempt,
                error=exc,
            )
        except Exception:
            logger.exception(
                "Poll unexpected error",
                op_id=op_id,
                attempt=attempt,
            )

        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY)

    logger.error(
        "Poll gave up after retries",
        max_retries=MAX_RETRIES,
        op_id=op_id,
    )
    return None


def parse_yandex_xml(xml_str: str) -> list[dict]:
    """
    Parse Yandex XML response into a list of {domain, description} dicts.
    """
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError as exc:
        logger.error("XML parse error", error=exc)
        return []

    seen: set[str] = set()
    out: list[dict] = []

    for group in root.findall(".//results/grouping/group"):
        categ = group.find("categ")
        if categ is None:
            continue

        domain = categ.get("name", "").lower().removeprefix("www.")
        if not domain or domain in seen:
            continue

        seen.add(domain)
        snippet: str | None = None
        found_title: str | None = None
        doc = group.find("doc")
        if doc is not None:
            passage = doc.find("passages/passage")
            if passage is not None:
                snippet = "".join(passage.itertext()).strip() or None
            # the title of the page Yandex found (not the site's home page):
            # it says what this site has for the query (owner 2026-12-03)
            title = doc.find("title")
            if title is not None:
                found_title = (
                    " ".join("".join(title.itertext()).split()) or None
                )

        out.append(
            {
                "domain": domain,
                "description": snippet,
                "found_title": found_title,
            }
        )

    logger.debug("XML parsed", unique_domains=len(out))
    return out


async def yandex_fetch_all(
    api_key: str,
    folder_id: str,
    user_id: str,
    query: str,
    total_results: int,
    groups_on_page: int = 100,
    docs_in_group: int = 1,
    region_id: int = 149,
    search_type: str = "SEARCH_TYPE_BE",
) -> list[dict]:
    """
    Fetch up to `total_results` unique domains from Yandex Web Search.

    Args:
        api_key:       Yandex Cloud Api-Key token.
        folder_id:     Yandex Cloud folder ID.
        user_id:       Caller identifier, propagated to results.
        query:         Search query string.
        total_results: Max domains to collect.
        groups_on_page: Domains per page (max 100).
        docs_in_group:  Documents per domain group.
        region:        Yandex region code (default 225 = RU).
        search_type:   Yandex search type (default SEARCH_TYPE_RU).

    Returns:
        List of result dicts with keys: user_id, query, region, domain,
        description, engine.
    """
    max_per_page = groups_on_page * docs_in_group
    pages_needed = math.ceil(total_results / max_per_page)
    seen: set[str] = set()
    combined: list[dict] = []

    logger.info(
        "Fetch start",
        query=query,
        want=total_results,
        pages=pages_needed,
        region=region_id,
        search_type=search_type,
    )

    async with aiohttp.ClientSession() as session:
        for page in range(pages_needed):
            failure: dict = {}
            sync = SEARCH_MODE != "async"
            answer = await post_search(
                session,
                api_key,
                query,
                page,
                folder_id,
                groups_on_page,
                docs_in_group,
                region_id,
                search_type,
                failure=failure,
                url=API_URL_SYNC if sync else API_URL_POST,
            )
            op_id = (answer or {}).get("id", "") if not sync else "sync"
            if not answer or not op_id:
                msg = (
                    "Yandex search failed: POST gave up after "
                    f"{MAX_RETRIES} retries (page={page}); "
                    f"Yandex answered {describe_failure(failure)}"
                )
                if page == 0:
                    logger.error(msg)
                    raise YandexSearchError(msg)
                logger.warning(
                    "No operation ID, aborting pagination",
                    page=page,
                )
                break

            if sync:
                op_data: dict | None = {"response": answer}
            else:
                op_data = await poll_search(session, api_key, op_id)
            if not op_data:
                msg = (
                    "Yandex search failed: poll gave up after "
                    f"{MAX_RETRIES} retries (op_id={op_id}, page={page})"
                )
                if page == 0:
                    logger.error(msg)
                    raise YandexSearchError(msg)
                logger.warning(
                    "No poll result, aborting pagination",
                    op_id=op_id,
                )
                break

            try:
                raw_b64: str = op_data["response"]["rawData"]
                xml_text = base64.b64decode(raw_b64).decode("utf-8")
            except (KeyError, ValueError) as exc:
                msg = (
                    "Yandex search failed: could not decode rawData "
                    f"(page={page}, error={exc})"
                )
                if page == 0:
                    logger.error(msg)
                    raise YandexSearchError(msg) from exc
                logger.error(
                    "Failed to decode rawData",
                    page=page,
                    error=exc,
                )
                break

            page_items = parse_yandex_xml(xml_text)
            added = 0
            for item in page_items:
                dom = item["domain"]
                if dom in seen:
                    continue
                seen.add(dom)
                combined.append(
                    {
                        "user_id": user_id,
                        "query": query,
                        "region": str(region_id),
                        "domain": dom,
                        "description": item["description"],
                        "found_title": item.get("found_title"),
                        "engine": "yandex",
                    }
                )
                added += 1
                if len(combined) >= total_results:
                    break

            logger.info(
                "Page done",
                page=page,
                added=added,
                collected=len(combined),
                total=total_results,
            )

            if len(combined) >= total_results:
                break

    logger.info("Fetch complete", collected=len(combined))
    return combined
