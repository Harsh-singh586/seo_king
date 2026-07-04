from datetime import date, timedelta
from urllib.parse import quote, urlencode

import httpx

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
SEARCH_CONSOLE_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
SEARCH_ANALYTICS_LOOKBACK_DAYS = 90
STRIKING_DISTANCE_MIN_POSITION = 10.0
STRIKING_DISTANCE_MAX_POSITION = 20.0


class GscError(Exception):
    pass


def build_auth_url(project_id: int, settings) -> str:
    if not settings.google_oauth_client_id:
        raise GscError("GOOGLE_OAUTH_CLIENT_ID is not configured.")
    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "response_type": "code",
        "scope": SEARCH_CONSOLE_SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": str(project_id),
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_tokens(code: str, settings) -> dict:
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise GscError("Google OAuth client credentials are not configured.")
    payload = {
        "code": code,
        "client_id": settings.google_oauth_client_id,
        "client_secret": settings.google_oauth_client_secret,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "grant_type": "authorization_code",
    }
    try:
        with httpx.Client(timeout=30) as client:
            response = client.post(GOOGLE_TOKEN_URL, data=payload)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise GscError(f"Google token exchange failed: {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        raise GscError(f"Could not reach Google OAuth endpoint: {exc}") from exc
    return response.json()


def refresh_access_token(refresh_token: str, settings) -> dict:
    payload = {
        "refresh_token": refresh_token,
        "client_id": settings.google_oauth_client_id,
        "client_secret": settings.google_oauth_client_secret,
        "grant_type": "refresh_token",
    }
    try:
        with httpx.Client(timeout=30) as client:
            response = client.post(GOOGLE_TOKEN_URL, data=payload)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise GscError(f"Google token refresh failed: {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        raise GscError(f"Could not reach Google OAuth endpoint: {exc}") from exc
    return response.json()


def save_connection(connection, project_id: int, site_url: str, tokens: dict) -> None:
    refresh_token = tokens.get("refresh_token", "")
    access_token = tokens.get("access_token", "")
    # Not used for any decision - get_valid_access_token always refreshes
    # before a sync rather than tracking exact expiry, since refresh tokens
    # are long-lived and this runs at most once per manual sync.
    expires_at = None

    existing = connection.execute(
        "SELECT * FROM gsc_connections WHERE project_id = ?",
        (project_id,),
    ).fetchone()

    if existing is not None:
        # A refresh happens without granting a new refresh_token - keep the
        # existing one rather than overwriting it with an empty value.
        stored_refresh_token = refresh_token or existing["refresh_token"]
        connection.execute(
            """
            UPDATE gsc_connections
            SET site_url = ?, refresh_token = ?, access_token = ?, access_token_expires_at = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE project_id = ?
            """,
            (site_url, stored_refresh_token, access_token, expires_at, project_id),
        )
    else:
        if not refresh_token:
            raise GscError(
                "Google did not return a refresh token. Revoke this app's access at "
                "https://myaccount.google.com/permissions and reconnect to get a fresh one."
            )
        connection.execute(
            """
            INSERT INTO gsc_connections (project_id, site_url, refresh_token, access_token, access_token_expires_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, site_url, refresh_token, access_token, expires_at),
        )
    connection.commit()


def get_connection(connection, project_id: int):
    return connection.execute(
        "SELECT * FROM gsc_connections WHERE project_id = ?",
        (project_id,),
    ).fetchone()


def get_valid_access_token(connection, project_id: int, settings) -> str | None:
    row = get_connection(connection, project_id)
    if row is None:
        return None
    # Access tokens are short-lived (~1 hour) and we don't track exact expiry
    # granularity here - simplest correct approach is to always refresh before
    # a Search Analytics call, since refresh tokens are long-lived and this
    # runs at most once per manual sync, not per page load.
    tokens = refresh_access_token(row["refresh_token"], settings)
    access_token = tokens.get("access_token", "")
    if not access_token:
        raise GscError("Google did not return an access token on refresh.")
    connection.execute(
        "UPDATE gsc_connections SET access_token = ?, updated_at = CURRENT_TIMESTAMP WHERE project_id = ?",
        (access_token, project_id),
    )
    connection.commit()
    return access_token


def disconnect(connection, project_id: int) -> None:
    connection.execute("DELETE FROM gsc_connections WHERE project_id = ?", (project_id,))
    connection.execute("DELETE FROM gsc_striking_distance_keywords WHERE project_id = ?", (project_id,))
    connection.commit()


def fetch_striking_distance_rows(access_token: str, site_url: str) -> list[dict]:
    end_date = date.today() - timedelta(days=3)  # GSC data has a reporting lag
    start_date = end_date - timedelta(days=SEARCH_ANALYTICS_LOOKBACK_DAYS)
    url = f"https://www.googleapis.com/webmasters/v3/sites/{quote(site_url, safe='')}/searchAnalytics/query"
    payload = {
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "dimensions": ["query", "page"],
        "rowLimit": 25000,
    }
    try:
        with httpx.Client(timeout=60) as client:
            response = client.post(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
                json=payload,
            )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise GscError(f"Search Console API error: {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        raise GscError(f"Could not reach Search Console API: {exc}") from exc

    rows = response.json().get("rows", [])
    striking_distance = []
    for row in rows:
        position = row.get("position", 0)
        if STRIKING_DISTANCE_MIN_POSITION <= position <= STRIKING_DISTANCE_MAX_POSITION:
            query, page = row["keys"]
            striking_distance.append(
                {
                    "query": query,
                    "page": page,
                    "impressions": int(row.get("impressions", 0)),
                    "clicks": int(row.get("clicks", 0)),
                    "position": position,
                    "ctr": row.get("ctr", 0.0),
                }
            )
    return striking_distance


def save_striking_distance_keywords(connection, project_id: int, keywords: list[dict]) -> None:
    connection.execute("DELETE FROM gsc_striking_distance_keywords WHERE project_id = ?", (project_id,))
    connection.executemany(
        """
        INSERT INTO gsc_striking_distance_keywords (project_id, query, page, impressions, clicks, position, ctr)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                project_id,
                keyword["query"],
                keyword["page"],
                keyword["impressions"],
                keyword["clicks"],
                keyword["position"],
                keyword["ctr"],
            )
            for keyword in keywords
        ],
    )
    connection.commit()


def opportunity_score(keyword: dict) -> float:
    return keyword["impressions"] * (21 - keyword["position"])


def list_striking_distance_keywords(connection, project_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM gsc_striking_distance_keywords WHERE project_id = ?",
        (project_id,),
    ).fetchall()
    keywords = [dict(row) for row in rows]
    keywords.sort(key=opportunity_score, reverse=True)
    return keywords


def sync_striking_distance_keywords(connection, project_id: int, settings) -> list[dict]:
    row = get_connection(connection, project_id)
    if row is None:
        raise GscError("This project is not connected to Search Console.")
    access_token = get_valid_access_token(connection, project_id, settings)
    keywords = fetch_striking_distance_rows(access_token, row["site_url"])
    save_striking_distance_keywords(connection, project_id, keywords)
    return list_striking_distance_keywords(connection, project_id)
