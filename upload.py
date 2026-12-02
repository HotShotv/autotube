"""AutoTube's complete YouTube upload flow, as a standalone script.

AutoTube (https://hotshotv.github.io/autotube/) is a personal desktop app that makes a Short and uploads it to its
owner's own YouTube channel. This file is the same upload code the app runs: Google sign-in with a Desktop OAuth
client, then a resumable videos.insert with YouTube's AI-content disclosure set.

Usage:  python upload.py VIDEO.mp4 "Title #shorts" "Description"
Needs:  pip install google-api-python-client google-auth-oauthlib
        client_secret.json (a Desktop app OAuth client) in the same folder
"""
import sys
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube"]  # upload, and set the owner's own channel description
TOKEN = Path("token.json")  # the sign-in token never leaves this computer


def youtube():
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None
    if not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES).run_local_server(port=0)
    TOKEN.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(path, title, description, tags=(), category_id="27"):
    """Upload one video to the signed-in user's own channel and return its id."""
    body = {"snippet": {"title": title[:100], "description": description[:5000], "tags": list(tags),
                        "categoryId": category_id},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}  # AI voice and AI-written script: disclosed
    request = youtube().videos().insert(part="snippet,status", body=body,
                                        media_body=MediaFileUpload(str(path), chunksize=-1, resumable=True))
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    video_id = upload(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    print("Uploaded: https://youtube.com/shorts/" + video_id)
