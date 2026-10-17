"""
AudioObject Schema Generator for IPO Bulletin.
Produces schema.org/AudioObject JSON-LD markup compliant with Google Structured Data standards.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any, Dict, Optional


def seconds_to_iso8601_duration(seconds: int) -> str:
    """Converts seconds to ISO 8601 duration string, e.g. 185s -> PT3M5S."""
    mins = seconds // 60
    secs = seconds % 60
    if mins > 0 and secs > 0:
        return f"PT{mins}M{secs}S"
    elif mins > 0:
        return f"PT{mins}M"
    else:
        return f"PT{secs}S"


def build_audio_object_schema(
    post_title: str,
    audio_url: str,
    duration_seconds: int,
    description: str = "",
    upload_date_iso: Optional[str] = None,
    language: str = "en-IN"
) -> Dict[str, Any]:
    """Generates schema.org/AudioObject dictionary."""
    upload_date = upload_date_iso or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    desc = description or f"Full audio narration of {post_title} by IPO Bulletin Editorial Desk."

    return {
        "@context": "https://schema.org",
        "@type": "AudioObject",
        "name": f"Audio Narration: {post_title}",
        "description": desc,
        "contentUrl": audio_url,
        "encodingFormat": "audio/mpeg",
        "duration": seconds_to_iso8601_duration(max(1, duration_seconds)),
        "uploadDate": upload_date,
        "inLanguage": language,
        "publisher": {
            "@type": "NewsMediaOrganization",
            "name": "IPO Bulletin",
            "url": "https://ipobulletin.com",
            "logo": {
                "@type": "ImageObject",
                "url": "https://ipobulletin.com/wp-content/uploads/2026/09/cropped-logo-1.png"
            }
        }
    }


def render_audio_schema_script_tag(schema_dict: Dict[str, Any]) -> str:
    import json
    return f'<script type="application/ld+json">\n{json.dumps(schema_dict, indent=2, ensure_ascii=False)}\n</script>'
