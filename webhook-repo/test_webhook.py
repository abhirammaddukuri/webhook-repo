import requests
import json
import time

URL = "http://localhost:5000/webhook"

push_payload = {
    "ref": "refs/heads/staging",
    "head_commit": {
        "id": "abc1234567890def",
        "timestamp": "2021-04-01T21:30:00Z"
    },
    "pusher": {
        "name": "Travis"
    }
}

pr_open_payload = {
    "action": "opened",
    "pull_request": {
        "id": 987654321,
        "created_at": "2021-04-01T09:00:00Z",
        "user": {"login": "Travis"},
        "head": {"ref": "staging"},
        "base": {"ref": "master"}
    }
}

pr_merge_payload = {
    "action": "closed",
    "pull_request": {
        "id": 123456789,
        "merged": True,
        "merged_at": "2021-04-02T12:00:00Z",
        "user": {"login": "Travis"},
        "head": {"ref": "dev"},
        "base": {"ref": "master"}
    }
}

print("Testing PUSH webhook...")
r1 = requests.post(URL, json=push_payload, headers={'X-GitHub-Event': 'push'})
print(r1.status_code, r1.text)

time.sleep(1)

print("Testing PR OPEN webhook...")
r2 = requests.post(URL, json=pr_open_payload, headers={'X-GitHub-Event': 'pull_request'})
print(r2.status_code, r2.text)

time.sleep(1)

print("Testing PR MERGE webhook...")
r3 = requests.post(URL, json=pr_merge_payload, headers={'X-GitHub-Event': 'pull_request'})
print(r3.status_code, r3.text)

print("Check the UI or /api/events to see results!")
