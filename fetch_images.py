
import json
import urllib.parse
import urllib.request
from pathlib import Path

OUTPUT = Path("output/images")
OUTPUT.mkdir(parents=True, exist_ok=True)

QUERIES = [
    "black hole",
    "star formation",
    "supernova explosion",
    "accretion disk",
    "event horizon",
    "galaxy space"
]

def download_image(query, index):
    params = urllib.parse.urlencode({
        "q": query,
        "media_type": "image",
        "page_size": 10
    })

    url = f"https://images-api.nasa.gov/search?{params}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTube-AI-Educational-Project"}
    )

    with urllib.request.urlopen(request, timeout=40) as response:
        data = json.loads(response.read())

    items = data.get("collection", {}).get("items", [])

    for item in items:
        links = item.get("links", [])
        if not links:
            continue

        image_url = links[0].get("href", "")

        if not image_url.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):
            continue

        try:
            image_request = urllib.request.Request(
                image_url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(
                image_request, timeout=40
            ) as image_response:
                content = image_response.read()

            if len(content) < 10000:
                continue

            path = OUTPUT / f"scene_{index}.jpg"
            path.write_bytes(content)

            print(f"Downloaded: {query}")
            return True

        except Exception as error:
            print("Image download failed:", error)

    print(f"No suitable image found: {query}")
    return False


def main():
    success = 0

    for index, query in enumerate(QUERIES, start=1):
        if download_image(query, index):
            success += 1

    print(f"Downloaded {success} images.")


if __name__ == "__main__":
    main()
