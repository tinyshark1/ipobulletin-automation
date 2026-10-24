"""Query public GitHub repositories for tinyshark1 to locate thehinduclub-portal and other repos."""
import json
import urllib.request

def main():
    url = "https://api.github.com/users/tinyshark1/repos?per_page=100"
    req = urllib.request.Request(url, headers={"User-Agent": "Antigravity-Assistant"})
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            print(f"Total public repos found: {len(data)}")
            for repo in data:
                print(f"- {repo.get('name')}: {repo.get('html_url')} (fork={repo.get('fork')}, default_branch={repo.get('default_branch')})")
    except Exception as e:
        print(f"Error querying GitHub API: {e}")

if __name__ == "__main__":
    main()
