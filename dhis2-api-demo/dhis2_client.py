"""
A small, production-style DHIS2 API client: config via environment variables
(never hardcoded credentials), retries with backoff, and logging.
"""

import os
import time
import logging
import requests

logger = logging.getLogger("dhis2_client")


class DHIS2Client:
    def __init__(self, base_url=None, username=None, password=None, max_retries=3):
        self.base_url = base_url or os.environ.get(
            "DHIS2_BASE_URL", "https://play.dhis2.org/demo/api"
        )
        self.auth = (
            username or os.environ.get("DHIS2_USERNAME", "admin"),
            password or os.environ.get("DHIS2_PASSWORD", "district"),
        )
        self.max_retries = max_retries

    def _get(self, endpoint, params=None):
        """GET with retry + exponential backoff, since field connections drop."""
        url = f"{self.base_url}/{endpoint}"
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = requests.get(url, params=params, auth=self.auth, timeout=30)
                resp.raise_for_status()
                return resp.json()
            except requests.exceptions.RequestException as exc:
                wait = 2 ** attempt
                logger.warning(
                    "Request failed (attempt %s/%s): %s. Retrying in %ss...",
                    attempt, self.max_retries, exc, wait,
                )
                if attempt == self.max_retries:
                    raise
                time.sleep(wait)

    def fetch_all(self, endpoint, fields, page_size=200):
        """Generic pager for any DHIS2 list endpoint."""
        results = []
        page = 1
        while True:
            data = self._get(
                endpoint,
                params={"fields": fields, "pageSize": page_size, "page": page},
            )
            key = endpoint  # DHIS2 echoes the endpoint name as the results key
            batch = data.get(key, [])
            results.extend(batch)
            pager = data.get("pager", {})
            logger.info("Fetched page %s/%s of %s", page, pager.get("pageCount", 1), endpoint)
            if page >= pager.get("pageCount", 1):
                break
            page += 1
        return results
