import asyncio
import inspect
import json
from contextlib import contextmanager

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agent.schemas import Calculate, Format
from app.agent.tool_registry import TOOLS
from app.config import Problem, Settings
from app.main import create_app
from app.tools import calculator, formatter

HIT = {
    "chunk_id": "c1",
    "score": 0.82,
    "content": "住宿标准每晚 400 元",
    "source": {
        "document_id": "d1",
        "document_name": "差旅报销制度.pdf",
        "page_number": 3,
        "paragraph_number": None,
        "section": "住宿标准",
    },
}


def call(name, args, number=1):
    return {
        "id": f"c{number}",
        "type": "function",
        "function": {
            "name": name,
            "arguments": args if isinstance(args, str) else json.dumps(args),
        },
    }


def calls(*items):
    return {"tool_calls": list(items), "content": None}


class MockServices:
    def __init__(self):
        self.replies = []
        self.requests = []
        self.hits = [HIT]
        self.rag_error = None
        self.ready = True
        self.delay = 0

    async def handle(self, req):
        self.requests.append(req)
        if req.url.path == "/api/ready":
            return httpx.Response(
                200 if self.ready else 503, json={"status": "ready" if self.ready else "degraded"}
            )
        if req.url.path == "/api/retrieval/search":
            if self.rag_error:
                raise self.rag_error
            return httpx.Response(200, json={"results": self.hits})
        if req.url.path == "/chat/completions":
            await asyncio.sleep(self.delay)
            message = self.replies.pop(0) if self.replies else {"content": "已完成"}
            return httpx.Response(200, json={"choices": [{"message": message}]})
        raise AssertionError(req.url)


@pytest.fixture
def services():
    return MockServices()


@pytest.fixture
def factory(tmp_path, services):
    @contextmanager
    def build(**kwargs):
        options = dict(
            app_env="test",
            database_path=tmp_path / "test.db",
            upload_dir=tmp_path / "uploads",
            deepseek_api_key="model-test",
            rag_internal_token="rag-test",
            rag_auth_header="Authorization",
            rag_api_url="http://knowledge-dango-backend:8000/api/retrieval/search",
            deepseek_base_url="https://api.deepseek.com",
            agent_max_rounds=5,
            max_upload_mb=1,
        )
        cfg = Settings(_env_file=None, **(options | kwargs))
        app = create_app(cfg, httpx.MockTransport(services.handle))
        with TestClient(app) as client:
            yield client

    return build


@pytest.fixture
def client(factory):
    with factory() as c:
        yield c


def new(c):
    result = c.post("/api/sessions")
    assert result.status_code == 201
    return "/api/sessions/" + result.json()["id"]


def ask(c, path=None, text="报销"):
    path = path or new(c)
    res = c.post(path + "/messages", json={"content": text})
    assert res.status_code == 200
    return res.json()


def test_full_flow_and_persistence(client, services):
    p = new(client)
    services.replies = [
        calls(call("search_knowledge_base", {"query": "住宿"})),
        calls(call("calculate", {"expression": "3 * 380"})),
        {
            "content": "<think>保密</think>住宿费 1140 元，未超标 [1] [8]。\n来源：虚构.pdf 第 9 页",
            "reasoning_content": "保密",
        },
    ]
    result = ask(client, p)
    assert [e["status"] for e in result["tool_calls"]] == ["success", "success"]
    assert client.get(p + "/tool-calls").json() == result["tool_calls"]
    assert client.get(p + "/messages").json() == result["messages"]
    assert client.get(p).json() == result
    final = result["messages"][-1]
    assert final["status"] == "done"
    assert "[1]" in final["content"] and "[8]" not in final["content"]
    for secret in ["model-test", "rag-test", "保密", "虚构"]:
        assert secret not in str(result)
    assert final["citations"] == [
        dict(index=1, score=0.82, excerpt=HIT["content"], chunk_id="c1", **HIT["source"])
    ]
    first, search, second, last = services.requests
    assert first.headers["authorization"] == "Bearer model-test"
    assert len(json.loads(first.content)["tools"]) == 4
    assert search.headers["authorization"] == "Bearer rag-test"
    assert json.loads(search.content) == {"query": "住宿", "top_k": 5, "score_threshold": 0.25}
    assert json.loads(second.content)["messages"][-1]["role"] == "tool"
    assert json.loads(last.content)["messages"][-1]["content"] == "3 * 380 = 1140"
    ask(client, p, "再核对一下")
    assert "1140" in json.loads(services.requests[-1].content)["messages"][-2]["content"]


@pytest.mark.parametrize(
    ("name", "args", "why"),
    [
        ("shell", {}, "未注册"),
        ("calculate", "{bad", "校验"),
        ("calculate", {"expression": 12}, "校验"),
        ("search_knowledge_base", {"query": "test", "top_k": 11}, "校验"),
        ("calculate", {"expression": "1+1", "max_rounds": 30}, "校验"),
        ("read_uploaded_file", {"file_id": "../outside"}, "校验"),
        ("read_uploaded_file", {"file_id": "a" * 32, "end_line": 201}, "200 行"),
        ("format_text", {"format": "summary", "text": "a" * 4001}, "校验"),
    ],
)
def test_invalid_calls(client, services, name, args, why):
    services.replies = [calls(call(name, args))]
    result = ask(client)
    event = result["tool_calls"][0]
    assert event["status"] == "failed" and why in event["error_message"]
    assert why in json.loads(services.requests[-1].content)["messages"][-1]["content"]
    assert result["messages"][-1]["status"] == "done"


def test_max_rounds_and_duplicates(factory, services):
    services.replies = [calls(call("calculate", {"expression": "1+1"}))] * 3
    with factory(agent_max_rounds=2) as c:
        result = ask(c)
        assert len(result["tool_calls"]) == 2
        assert "重复" in result["tool_calls"][-1]["error_message"]
        assert "上限" in result["messages"][-1]["content"]


def test_multiple_tools_and_controlled_failure(client, services, monkeypatch):
    async def broken(ctx, args):
        raise RuntimeError("private details")

    monkeypatch.setitem(TOOLS, "broken", (Calculate, broken, "test"))
    services.replies = [
        calls(call("broken", {"expression": "0"}), call("calculate", {"expression": "3+5"}, 2))
    ]
    result = ask(client)
    assert [e["status"] for e in result["tool_calls"]] == ["failed", "success"]
    assert "private" not in str(result)
    assert [
        m["tool_call_id"] for m in json.loads(services.requests[-1].content)["messages"][-2:]
    ] == ["c1", "c2"]


@pytest.mark.parametrize("failure", [httpx.ReadTimeout("timeout"), httpx.ConnectError("offline")])
def test_rag_errors(client, services, failure):
    services.rag_error = failure
    services.replies = [
        calls(call("search_knowledge_base", {"query": "住宿"})),
        {"content": "无法核实 [1]"},
    ]
    result = ask(client)
    message = result["tool_calls"][0]["error_message"]
    assert ("超时" if isinstance(failure, httpx.ReadTimeout) else "不可用") in message
    assert not result["messages"][-1]["citations"]


def test_file_isolation_and_deletion(client, services, tmp_path):
    owner = new(client)
    another = new(client)
    upload = client.post(
        owner + "/files", files={"file": ("readme.md", b"start\ncontent\nend", "text/markdown")}
    )
    assert upload.status_code == 201
    fid = upload.json()["id"]
    assert "stored_name" not in upload.json()
    req = calls(call("read_uploaded_file", {"file_id": fid, "start_line": 2, "end_line": 2}))
    services.replies = [req, {"content": "ok"}, req]
    assert "找不到" in ask(client, another)["tool_calls"][0]["error_message"]
    assert ask(client, owner)["tool_calls"][0]["result_summary"] == "content\n"
    assert client.delete(another + "/files/" + fid).status_code == 404
    assert client.delete(owner + "/files/" + fid).status_code == 204
    assert not client.get(owner + "/files").json()
    assert client.delete(owner).status_code == 204
    assert not (tmp_path / "uploads" / owner.split("/")[-1]).exists()
    assert client.get(owner).status_code == 404
    client.cookies.clear()
    assert client.get(another).status_code == 404
    assert client.get("/api/sessions").json() == []


def test_upload_rejections(client):
    p = new(client) + "/files"
    for name, data in [
        ("a.txt", b""),
        ("../x.txt", b"text"),
        ("x.pdf", b"text"),
        ("x.md", b"\xff"),
        ("x.txt", b"\0"),
    ]:
        assert client.post(p, files={"file": (name, data, "text/plain")}).status_code == 400
    assert (
        client.post(p, files={"file": ("a.txt", b"x" * 1048577, "text/plain")}).status_code == 413
    )


def test_stored_path_and_limit(factory, services):
    with factory(max_tool_result_chars=128) as c:
        p = new(c)
        fid = c.post(p + "/files", files={"file": ("a.txt", b"x" * 8000, "text/plain")}).json()[
            "id"
        ]
        req = calls(call("read_uploaded_file", {"file_id": fid}))
        services.replies = [req, {"content": "ok"}, req]
        output = ask(c, p)["tool_calls"][0]["result_summary"]
        assert len(output) <= 128 and "截断" in output
        c.app.state.db.execute("UPDATE files SET stored_name='../outside' WHERE id=?", fid)
        assert "路径" in ask(c, p)["tool_calls"][-1]["error_message"]


@pytest.mark.parametrize(
    "expression", ["1/0", "open('x')", "2**10", "1//2", "2%3", "x+1", "1e5", "4..2"]
)
def test_calculator_rejections(expression):
    assert "eval(" not in inspect.getsource(calculator)
    with pytest.raises(Problem):
        asyncio.run(calculator.run(None, Calculate(expression=expression)))


def test_arithmetic():
    assert asyncio.run(calculator.run(None, Calculate(expression="(-0.1 + 0.3) × 6 ÷ 2"))).endswith(
        "= 0.6"
    )


@pytest.mark.parametrize("fmt", ["numbered_list", "bullet_list", "markdown_table", "summary"])
def test_formatter(fmt):
    assert "alpha" in asyncio.run(formatter.run(None, Format(text="alpha\nbeta", format=fmt)))


def test_timeout(factory, services):
    services.delay = 0.2
    with factory(agent_total_timeout_seconds=0.05) as c:
        assert "超时" in ask(c)["messages"][-1]["content"]


def test_tool_deadline(factory, services, monkeypatch):
    async def slow(ctx, args):
        await asyncio.sleep(1)

    monkeypatch.setitem(TOOLS, "slow", (Calculate, slow, "test"))
    services.replies = [calls(call("slow", {"expression": "2"}))]
    with factory(tool_timeout_seconds=0.01) as c:
        assert "超时" in ask(c)["tool_calls"][0]["error_message"]


def test_ready_and_liveness(client, services):
    assert client.get("/api/ready").status_code == 200
    services.ready = False
    assert client.get("/api/ready").status_code == 503
    assert client.get("/api/health").json()["status"] == "alive"


def test_invalid_model(client, services):
    for reply in [{}, {"content": "  "}, {"tool_calls": [{}]}]:
        services.replies = [reply]
        assert ask(client)["messages"][-1]["status"] == "error"


def test_local_demo(factory, services):
    with factory(deepseek_api_key="", rag_internal_token="") as c:
        assert "1140" in ask(c, text="3 × 380")["messages"][-1]["content"]
        assert c.get("/api/ready").status_code == 503
        assert not services.requests


def test_origin_and_limit(factory):
    with factory(rate_limit=2) as c:
        assert (
            c.post("/api/sessions", headers={"origin": "https://other.example"}).status_code == 403
        )
        new(c)
        assert c.get("/api/sessions").status_code == 200
        assert c.get("/api/sessions").status_code == 429
