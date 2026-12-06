"""Read contribution activity, repository statistics, and language sizes from the GitHub GraphQL API."""
import json
from collections import Counter
from datetime import date, datetime, time, timezone
from urllib.request import Request, urlopen

LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
DAYS_QUERY = """
query SeoulCalendar($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    createdAt
    pinnedItems(first: 6, types: [REPOSITORY]) {
      nodes { ... on Repository { name nameWithOwner url visibility } }
    }
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount contributionLevel } } }
    }
  }
}
"""
LANGUAGE_FIELDS = """
  edges { size node { name } }
  pageInfo { hasNextPage endCursor }
"""
REPOS_QUERY = """
query SeoulRepositories($login: String!, $after: String) {
  user(login: $login) {
    repositories(first: 40, after: $after, ownerAffiliations: [OWNER], privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        id name nameWithOwner url stargazerCount
        latestRelease { tagName publishedAt isDraft isPrerelease url }
        languages(first: 100) { %s }
      }
    }
  }
}
""" % LANGUAGE_FIELDS
MORE_LANGUAGES = """
query SeoulLanguages($id: ID!, $after: String!) {
  node(id: $id) {
    ... on Repository { languages(first: 100, after: $after) { %s } }
  }
}
""" % LANGUAGE_FIELDS


def graphql(token, query, variables):
    request = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": query, "variables": variables}).encode(),
                      headers={"Authorization": f"Bearer {token}", "User-Agent": "seoul-pixel-profile",
                               "Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise ValueError(" / ".join(error["message"] for error in payload["errors"]))
    return payload["data"]


def fetch_activity(login, token, start, now):
    since = datetime.combine(start, time.min, tzinfo=timezone.utc)
    variables = {"login": login, "from": since.isoformat(), "to": now.isoformat()}
    user = graphql(token, DAYS_QUERY, variables)["user"]
    if user is None:
        raise ValueError(f"GitHub user not found: {login}")
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    days = {}
    for week in calendar["weeks"]:
        for item in week["contributionDays"]:
            day = date.fromisoformat(item["date"])
            if start <= day <= now.date():
                days[day] = item["contributionCount"], LEVELS.index(item["contributionLevel"])
    if not days:
        raise ValueError("GitHub returned no calendar dates.")
    pinned = next((item for item in user["pinnedItems"]["nodes"]
                   if item and item.get("visibility") == "PUBLIC"), None)
    return days, user["createdAt"][:10], pinned


def fetch_repositories(login, token):
    languages = Counter()
    stats = dict(repos=0, stars=0)
    newest = None
    featured = None
    cursor = None
    while True:
        data = graphql(token, REPOS_QUERY, {"login": login, "after": cursor})
        repositories = data["user"]["repositories"]
        for repo in repositories["nodes"]:
            stats["repos"] += 1
            stats["stars"] += repo["stargazerCount"]
            if repo["name"].casefold() != login.casefold():
                rank = (-repo["stargazerCount"], repo["nameWithOwner"].casefold())
                if featured is None or rank < featured[0]:
                    featured = (rank, {key: repo[key] for key in ("name", "nameWithOwner", "url")})
            release = repo["latestRelease"]
            if release and release["publishedAt"] and not release["isDraft"] and not release["isPrerelease"]:
                if newest is None or (release["publishedAt"], repo["name"]) > (newest["publishedAt"], newest["name"]):
                    newest = {**release, "name": repo["name"], "nameWithOwner": repo["nameWithOwner"]}
            page = repo["languages"]
            while True:
                for edge in page["edges"]:
                    languages[edge["node"]["name"]] += edge["size"]
                if not page["pageInfo"]["hasNextPage"]:
                    break
                variables = {"id": repo["id"], "after": page["pageInfo"]["endCursor"]}
                page = graphql(token, MORE_LANGUAGES, variables)["node"]["languages"]
        if not repositories["pageInfo"]["hasNextPage"]:
            return languages, stats, newest, featured[1] if featured else None
        cursor = repositories["pageInfo"]["endCursor"]


PULL_REQUESTS = """
query SeoulMail($login: String!, $after: String) {
  user(login: $login) {
    pullRequests(first: 100, after: $after, states: MERGED, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes { id number url mergedAt updatedAt repository { name nameWithOwner visibility owner { login } } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""


def fetch_mail(login, token, start, end, count_days=False):
    """Find a public merged PR, plus dated public merges if the official calendar is empty."""
    cursor = None
    own = None
    external = None
    dated = Counter()
    seen = set()
    while True:
        page = graphql(token, PULL_REQUESTS, {"login": login, "after": cursor})["user"]["pullRequests"]
        for pull in page["nodes"]:
            repo = pull.get("repository")
            if not repo or repo["visibility"] != "PUBLIC" or not pull["mergedAt"] or pull["id"] in seen:
                continue
            seen.add(pull["id"])
            day = date.fromisoformat(pull["mergedAt"][:10])
            if count_days and start <= day <= end:
                dated[day] += 1
            if repo["owner"]["login"].casefold() != login.casefold():
                if external is None:
                    external = {**pull, "external": True}
            elif own is None:
                own = {**pull, "external": False}
        oldest_update = page["nodes"][-1]["updatedAt"][:10] if page["nodes"] else None
        # A PR updated before the window cannot have been merged inside it.
        read_window = count_days and (oldest_update is None or oldest_update >= start.isoformat())
        if not page["pageInfo"]["hasNextPage"] or (external is not None and not read_window):
            return external or own, dated
        cursor = page["pageInfo"]["endCursor"]
