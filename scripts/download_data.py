import os
import urllib.request

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

FILES = {
    "books.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv",
    "tags.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/tags.csv",
    "book_tags.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/book_tags.csv",
    "ratings.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/ratings.csv",
}

def download_file(filename, url):
    dest_path = os.path.join(DATA_DIR, filename)
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000:
        print(f"[OK] {filename} already exists ({os.path.getsize(dest_path):,} bytes). Skipping.")
        return

    print(f"Downloading {filename} from {url}...")
    headers = {"User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, headers=headers)
    
    with urllib.request.urlopen(req) as resp, open(dest_path, "wb") as out_file:
        total = int(resp.headers.get("Content-Length", 0))
        downloaded = 0
        chunk_size = 1024 * 1024  # 1 MB
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            out_file.write(chunk)
            downloaded += len(chunk)
            if total > 0:
                percent = (downloaded / total) * 100
                print(f"  {filename}: {downloaded / (1024*1024):.1f}MB / {total / (1024*1024):.1f}MB ({percent:.1f}%)", end="\r")
            else:
                print(f"  {filename}: {downloaded / (1024*1024):.1f}MB", end="\r")
    print(f"\n[DONE] Saved {filename} ({os.path.getsize(dest_path):,} bytes).")

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    for filename, url in FILES.items():
        download_file(filename, url)
    print("All Goodbooks-10k datasets downloaded successfully!")

if __name__ == "__main__":
    main()

