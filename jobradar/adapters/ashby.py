import requests
from jobradar.adapters.base import ATSAdapter, Posting, to_plain_text

_API = "https://api.ashbyhq.com/posting-api/job-board/{slug}"


def _all_locations(job: dict) -> str:
    """Join a posting's primary + secondary locations into one string.

    Ashby exposes multi-city roles as a primary `location` plus a
    `secondaryLocations` list; the matcher's geography filter (DESIGN §4.4) is a
    substring check, so a role whose primary city is outside the user's set but
    whose secondary city qualifies (e.g. "San Francisco, CA" primary, "London,
    UK" secondary) is dropped unless every city is surfaced. Dedupe, keep order.
    """
    names = [job.get("location", "") or ""]
    for sec in job.get("secondaryLocations") or []:
        names.append((sec or {}).get("location", "") or "")
    seen, out = set(), []
    for name in names:
        name = name.strip()
        if name and name not in seen:
            seen.add(name)
            out.append(name)
    return "; ".join(out)


class AshbyAdapter(ATSAdapter):
    def fetch(self, slug: str, with_content: bool = False) -> list[Posting]:
        resp = requests.get(_API.format(slug=slug), timeout=15)
        resp.raise_for_status()
        jobs = resp.json().get("jobs", [])
        postings = []
        for job in jobs:
            # Only surface roles actually listed on the public board
            if job.get("isListed") is False:
                continue
            postings.append(Posting(
                job_id=str(job["id"]),
                title=job.get("title", ""),
                location=_all_locations(job),
                url=job.get("jobUrl", "") or job.get("applyUrl", ""),
                description=to_plain_text(job.get("descriptionPlain")),  # already plain
                raw=job,
            ))
        return postings
