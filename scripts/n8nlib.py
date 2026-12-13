"""Tiny helper for building importable n8n workflow JSON files (no credentials inside)."""
import json
import uuid

NS = uuid.UUID("6f1c2a52-3c1e-4b8e-9a51-0f5c3a7d2b10")

SETTINGS = {
    "executionOrder": "v1",
    "saveDataErrorExecution": "all",
    "saveDataSuccessExecution": "all",
    "saveManualExecutions": True,
    "timezone": "Europe/Sofia",
    "callerPolicy": "workflowsFromSameOwner",
}


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


class WF:
    def __init__(self, name):
        self.name = name
        self.nodes = []
        self.connections = {}
        self._names = set()

    def add(self, name, type_, version, params, pos, **extra):
        assert name not in self._names, f"duplicate node {name}"
        self._names.add(name)
        node = {
            "parameters": params,
            "id": uid(self.name, name),
            "name": name,
            "type": type_,
            "typeVersion": version,
            "position": [int(pos[0] * 260), int(pos[1] * 200)],
        }
        node.update(extra)
        self.nodes.append(node)
        return name

    def link(self, src, dst, out=0, inp=0):
        assert src in self._names and dst in self._names, (src, dst)
        outs = self.connections.setdefault(src, {}).setdefault("main", [])
        while len(outs) <= out:
            outs.append([])
        outs[out].append({"node": dst, "type": "main", "index": inp})

    def ai(self, sub, root, kind):
        assert sub in self._names and root in self._names, (sub, root)
        self.connections.setdefault(sub, {}).setdefault(kind, [[]])[0].append(
            {"node": root, "type": kind, "index": 0})

    def sticky(self, name, text, pos, w=520, h=260, color=7):
        return self.add(name, "n8n-nodes-base.stickyNote", 1,
                        {"content": text, "height": h, "width": w, "color": color}, pos)

    def to_json(self):
        return {
            "name": self.name,
            "nodes": self.nodes,
            "connections": self.connections,
            "pinData": {},
            "settings": dict(SETTINGS),
            "meta": {"templateCredsSetupCompleted": False},
            "tags": [],
        }

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_json(), f, ensure_ascii=False, indent=2)
            f.write("\n")


# ---------- node factories ----------

def cond_bool(expr, wf, key, negate=False):
    return {
        "id": uid(wf, key),
        "leftValue": expr,
        "rightValue": "",
        "operator": {"type": "boolean", "operation": "false" if negate else "true", "singleValue": True},
    }


def if_params(expr, wf, key):
    return {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": [cond_bool(expr, wf, key)],
            "combinator": "and",
        },
        "options": {},
    }


def IF(w, name, expr, pos):
    return w.add(name, "n8n-nodes-base.if", 2.2, if_params(expr, w.name, name), pos)


def CODE(w, name, js, pos, **extra):
    return w.add(name, "n8n-nodes-base.code", 2, {"jsCode": js.strip() + "\n"}, pos, **extra)


def SET(w, name, fields, pos, include_other=True):
    """fields: list of (name, value, type) ; value strings starting with '=' are expressions."""
    assignments = [
        {"id": uid(w.name, name, f), "name": f, "value": v, "type": t} for f, v, t in fields
    ]
    params = {"mode": "manual", "assignments": {"assignments": assignments}, "options": {}}
    if include_other:
        params["includeOtherFields"] = True
    return w.add(name, "n8n-nodes-base.set", 3.4, params, pos)


def WEBHOOK(w, name, path, pos):
    return w.add(name, "n8n-nodes-base.webhook", 2,
                 {"httpMethod": "POST", "path": path, "authentication": "headerAuth",
                  "responseMode": "responseNode", "options": {}},
                 pos, webhookId=uid(w.name, "webhook", path))


def RESPOND_STATIC(w, name, code, body, pos):
    return w.add(name, "n8n-nodes-base.respondToWebhook", 1.1,
                 {"respondWith": "json", "responseBody": json.dumps(body, ensure_ascii=False),
                  "options": {"responseCode": code}}, pos)


def RESPOND_DYNAMIC(w, name, pos):
    """Expects $json = {status: <http>, body: {...}}"""
    return w.add(name, "n8n-nodes-base.respondToWebhook", 1.1,
                 {"respondWith": "json", "responseBody": "={{ JSON.stringify($json.body) }}",
                  "options": {"responseCode": "={{ $json.status }}"}}, pos)


def RESPOND_JSON(w, name, pos):
    return w.add(name, "n8n-nodes-base.respondToWebhook", 1.1,
                 {"respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
                  "options": {"responseCode": 200}}, pos)


# Self-hosted: every data node is an n8n Postgres node (credential "FCD Postgres data" = role fcd_n8n).
PG_COND = {"eq": "equal", "gte": ">=", "lt": "<", "gt": ">", "lte": "<=", "neq": "!="}


def _tbl(table):
    return {"schema": {"__rl": True, "mode": "list", "value": "public"},
            "table": {"__rl": True, "mode": "list", "value": table, "cachedResultName": table}}


def SB_GET(w, name, table, key, value_expr, pos, limit=1, return_all=False, extra_conditions=None, **extra):
    conds = [{"column": key, "condition": "equal", "value": value_expr}] if key else []
    conds += [{"column": c["keyName"], "condition": PG_COND[c["condition"]], "value": c["keyValue"]}
              for c in (extra_conditions or [])]
    params = {"operation": "select", **_tbl(table), "options": {}}
    if return_all:
        params["returnAll"] = True
    else:
        params["limit"] = limit
    if conds:
        params["where"] = {"values": conds}
    base = {"alwaysOutputData": True, "retryOnFail": True, "maxTries": 3, "waitBetweenTries": 1000}
    base.update(extra)
    return w.add(name, "n8n-nodes-base.postgres", 2.6, params, pos, **base)


def _cols(matching):
    return {"mappingMode": "autoMapInputData", "value": {}, "matchingColumns": matching, "schema": [],
            "attemptToConvertTypes": False, "convertFieldsToString": False}


def SB_INSERT(w, name, table, pos, **extra):
    return w.add(name, "n8n-nodes-base.postgres", 2.6,
                 {"operation": "insert", **_tbl(table), "columns": _cols([]), "options": {}}, pos, **extra)


def SB_UPDATE_BY_ID(w, name, table, pos, **extra):
    return w.add(name, "n8n-nodes-base.postgres", 2.6,
                 {"operation": "update", **_tbl(table), "columns": _cols(["id"]), "options": {}}, pos, **extra)


def GEMINI(w, name, model, pos):
    return w.add(name, "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1,
                 {"modelName": model, "options": {"temperature": 0}}, pos)


def PARSER(w, name, schema, pos):
    return w.add(name, "@n8n/n8n-nodes-langchain.outputParserStructured", 1.2,
                 {"schemaType": "manual", "inputSchema": json.dumps(schema, ensure_ascii=False, indent=2)}, pos)


def CHAIN(w, name, text, system, pos, image_key=None, **extra):
    msgs = [{"message": system}]
    if image_key:
        msgs.append({"type": "HumanMessagePromptTemplate", "messageType": "imageBinary",
                     "binaryImageDataKey": image_key, "imageDetail": "auto"})
    return w.add(name, "@n8n/n8n-nodes-langchain.chainLlm", 1.5,
                 {"promptType": "define", "text": text, "hasOutputParser": True,
                  "messages": {"messageValues": msgs}}, pos, **extra)


def GMAIL_SEND(w, name, pos, **extra):
    return w.add(name, "n8n-nodes-base.gmail", 2.1,
                 {"sendTo": "={{ $json.to }}", "subject": "={{ $json.subject }}", "emailType": "text",
                  "message": "={{ $json.body }}",
                  "options": {"appendAttribution": False, "senderName": "FreshBox"}},
                 pos, webhookId=uid(w.name, "gmail", name), **extra)


def EXEC_WF(w, name, cached_name, inputs, pos, wait=True):
    schema = [{"id": k, "displayName": k, "required": False, "defaultMatch": False, "display": True,
               "canBeUsedToMatch": True, "type": "string", "removed": False} for k in inputs]
    return w.add(name, "n8n-nodes-base.executeWorkflow", 1.2,
                 {"workflowId": {"__rl": True, "value": "", "mode": "list", "cachedResultName": cached_name},
                  "workflowInputs": {"mappingMode": "defineBelow", "value": inputs, "matchingColumns": [],
                                     "schema": schema, "attemptToConvertTypes": False,
                                     "convertFieldsToString": True},
                  "options": {"waitForSubWorkflow": wait}}, pos)


def ERR_JS(node_label, code="INTERNAL", ctx_node="Normalize input", ctx_field="delivery_number"):
    return f"""
// Shapes one row for public.error_log from an error output (or a failed AI result)
const src = $input.first().json ?? {{}};
const e = src.error ?? src.classifier_error ?? src;
let message = typeof e === 'string' ? e : (e?.message ?? e?.description ?? JSON.stringify(e));
if (e && typeof e === 'object' && e.description && e.message && e.description !== e.message) message = `${{e.message}} – ${{e.description}}`;
const cfg = $('Config').first().json;
const ctx = $('{ctx_node}').isExecuted ? $('{ctx_node}').first().json : {{}};
return [{{ json: {{
  workflow_name: $workflow.name,
  node_name: '{node_label}',
  error_code: '{code}',
  error_message: String(message ?? 'Unknown error').slice(0, 2000),
  execution_id: String($execution.id),
  execution_url: cfg.n8n_url ? `${{cfg.n8n_url}}/workflow/${{$workflow.id}}/executions/${{$execution.id}}` : null,
  payload: {{ {ctx_field}: ctx.{ctx_field} ?? null, mode: $execution.mode }}
}} }}];
"""


def read_prompt(root, name):
    with open(f"{root}/prompts/{name}", encoding="utf-8") as f:
        return f.read().strip()
