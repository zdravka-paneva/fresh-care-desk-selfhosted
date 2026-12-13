#!/usr/bin/env python3
"""Builds n8n import files for the self-hosted stack: credentials (from env vars, never
printed) and the 8 workflows with fixed IDs, credentials wired in, Config filled,
WF-2 -> WF-3 link and Error Workflow = WF-9. Output dir is given as argv[1] (mode 700)."""
import json, os, sys, glob, pathlib

out = pathlib.Path(sys.argv[1]); (out / "wf").mkdir(parents=True, exist_ok=True)
E = os.environ
APP, N8N, OWNER = f"https://{E['APP_HOST']}", f"https://{E['N8N_HOST']}", E["OWNER_EMAIL"]

C = {  # fixed credential ids
    "data": ("fcdCredPgData001", "FCD Postgres data", "postgres"),
    "ro": ("fcdCredPgRead001", "FCD Postgres read-only", "postgres"),
    "mem": ("fcdCredPgMemo001", "FCD Postgres memory", "postgres"),
    "hdr": ("fcdCredWebhook01", "FCD Webhook secret", "httpHeaderAuth"),
    "gem": ("fcdCredGemini001", "FCD Gemini", "googlePalmApi"),
    "gmail": ("fcdCredGmail0001", "FCD Gmail", "gmailOAuth2"),
}
pg = lambda user, pw: {"host": "db", "database": "freshcare", "user": user, "password": E[pw],
                       "port": 5432, "ssl": "disable", "allowUnauthorizedCerts": False, "sshTunnel": False}
WF_ONLY = E.get("WF_ONLY") == "1"   # re-import workflows only (credentials already in n8n)
data = {} if WF_ONLY else {
    "data": pg("fcd_n8n", "FCD_N8N_PASSWORD"),
    "ro": pg("fcd_readonly", "FCD_READONLY_PASSWORD"),
    "mem": pg("fcd_memory", "FCD_MEMORY_PASSWORD"),
    "hdr": {"name": "X-Webhook-Secret", "value": E["N8N_WEBHOOK_SECRET"]},
    "gem": {"host": "https://generativelanguage.googleapis.com", "apiKey": E["GEMINI_API_KEY"]},
    "gmail": {"clientId": E["GMAIL_CLIENT_ID"], "clientSecret": E["GMAIL_CLIENT_SECRET"]},
}
creds = [] if WF_ONLY else [{"id": i, "name": n, "type": t, "data": data[k]} for k, (i, n, t) in C.items()]
if not WF_ONLY:
    fd = os.open(out / "creds.json", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(creds, f)

ref = lambda k: {"id": C[k][0], "name": C[k][1]}
WF_IDS = {"WF-1": "fcdWf1KbIngest00", "WF-2": "fcdWf2Intake0000", "WF-3": "fcdWf3Approval00",
          "WF-4": "fcdWf4Track00000", "WF-5": "fcdWf5StaffSend0", "WF-6": "fcdWf6Assistant0",
          "WF-7": "fcdWf7Report0000", "WF-9": "fcdWf9Errors0000"}
CFG = {"n8n_url": N8N, "app_url": APP, "approver_email": OWNER, "manager_email": OWNER, "admin_email": OWNER}

src = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent / "n8n"
for f in sorted(src.glob("WF-*.json")):
    w = json.loads(f.read_text()); key = f.name[:4]
    w["id"] = WF_IDS[key]; w["active"] = False
    if key != "WF-9": w["settings"]["errorWorkflow"] = WF_IDS["WF-9"]
    for n in w["nodes"]:
        t, p = n["type"], n["parameters"]
        if t in ("n8n-nodes-base.postgres", "@n8n/n8n-nodes-langchain.vectorStorePGVector"):
            n["credentials"] = {"postgres": ref("data")}
        elif t == "n8n-nodes-base.postgresTool":
            n["credentials"] = {"postgres": ref("ro")}
        elif t == "@n8n/n8n-nodes-langchain.memoryPostgresChat":
            n["credentials"] = {"postgres": ref("mem")}
        elif t in ("@n8n/n8n-nodes-langchain.lmChatGoogleGemini", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini"):
            n["credentials"] = {"googlePalmApi": ref("gem")}
        elif t == "n8n-nodes-base.gmail":
            n["credentials"] = {"gmailOAuth2": ref("gmail")}
        elif (t == "n8n-nodes-base.webhook" and p.get("authentication") == "headerAuth") or \
             (t == "n8n-nodes-base.httpRequest" and p.get("genericAuthType") == "httpHeaderAuth"):
            n["credentials"] = {"httpHeaderAuth": ref("hdr")}
        elif t == "n8n-nodes-base.executeWorkflow":
            p["workflowId"] = {"__rl": True, "value": WF_IDS["WF-3"], "mode": "list",
                               "cachedResultName": "WF-3 Approval & Reply"}
        if n["name"] == "Config":
            for a in p["assignments"]["assignments"]:
                if a["name"] in CFG: a["value"] = CFG[a["name"]]
    (out / "wf" / f.name).write_text(json.dumps(w, ensure_ascii=False))
print("prepared", len(creds), "credentials and", len(list((out / "wf").glob("*.json"))), "workflows")
