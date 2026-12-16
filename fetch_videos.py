
import json
import urllib.parse
import urllib.request
from pathlib import Path

OUTPUT = Path("output/videos")
OUTPUT.mkdir(parents=True, exist_ok=True)

QUERIES = [
    "black hole animation",
    "galaxy simulation",
    "supernova animation",
    "star formation",
    "space telescope"
]

def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTube-Educational-Project"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())

def download_video(query, index):
    try:
        params = urllib.parse.urlencode({
            "q": query,
            "media_type": "video",
            "page_size": 10
        })

        results = get_json(
            "https://images-api.nasa.gov/search?" + params
        )

        items = results.get("collection", {}).get("items", [])

        for item in items:
            data = item.get("data", [{}])[0]
            nasa_id = data.get("nasa_id")

            if not nasa_id:
                continue

            try:
                manifest = get_json(
                    "https://images-api.nasa.gov/asset/"
                    + urllib.parse.quote(nasa_id, safe="")
                )

                files = [
                    x.get("href", "")
                    for x in manifest.get("collection", {}).get("items", [])
                ]

                videos = [
                    x for x in files
                    if x.lower().split("?")[0].endswith(".mp4")
                ]

                if not videos:
                    continue

                for video_url in videos:
                    try:
                        request = urllib.request.Request(
                            video_url,
                            headers={"User-Agent": "Mozilla/5.0"}
                        )

                        with urllib.request.urlopen(
                            request, timeout=120
                        ) as response:
                            content = response.read()

                        if len(content) < 100000:
                            continue

                        path = OUTPUT / f"scene_{index}.mp4"
                        path.write_bytes(content)

                        print("Downloaded:", query)
                        return True

                    except Exception as error:
                        print("Video download failed:", error)

            except Exception as error:
                print("Skipping NASA result:", error)

        print("No video found:", query)
        return False

    except Exception as error:
        print("Search failed:", query, error)
        return False

def main():
    success = 0

    for index, query in enumerate(QUERIES, start=1):
        if download_video(query, index):
            success += 1

    print(f"Total videos downloaded: {success}")

if __name__ == "__main__":
    main()
