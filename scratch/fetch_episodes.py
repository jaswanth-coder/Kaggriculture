import json
import urllib.request
import sys

def fetch_episodes(submission_id):
    url = "https://www.kaggle.com/api/v1/episodes/list"
    data = json.dumps({"submissionId": int(submission_id)}).encode("utf-8")
    
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            res = json.loads(response.read().decode("utf-8"))
            print(f"Successfully fetched {len(res.get('result', {}).get('episodes', []))} episodes!")
            return res
    except Exception as e:
        print(f"Failed to fetch episodes: {e}")
        return None

if __name__ == "__main__":
    sub_id = sys.argv[1] if len(sys.argv) > 1 else "55501650"
    res = fetch_episodes(sub_id)
    if res:
        # Print first few episodes meta
        episodes = res.get('result', {}).get('episodes', [])
        for ep in episodes[:5]:
            print(f"Episode ID: {ep.get('id')}, Status: {ep.get('status')}")
