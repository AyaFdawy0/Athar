"""Automated tests. The OpenAI client is replaced with a fake, so no API key is
used and no cost is incurred. Run with:  python -m pytest -v
"""
import hashlib
import io
import json
import math
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-real")

import app as app_module  # noqa: E402
import student_services as ss  # noqa: E402
from assistant_tools import run_tool  # noqa: E402
from usage_tracker import UsageTracker, token_cost  # noqa: E402


# ---------------------------------------------------------------- fakes
def fake_vector(text, dims=64):
    """Deterministic bag-of-words vector so related text has high similarity."""
    vec = [0.0] * dims
    for word in text.lower().split():
        word = "".join(ch for ch in word if ch.isalnum())
        if word:
            vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % dims] += 1.0
    return vec


class FakeEmbeddings:
    def create(self, model, input):
        data = [SimpleNamespace(embedding=fake_vector(t)) for t in input]
        tokens = sum(len(t.split()) for t in input)
        return SimpleNamespace(data=data, usage=SimpleNamespace(total_tokens=tokens))


def tool_call(call_id, name, args):
    return SimpleNamespace(id=call_id, type="function",
                           function=SimpleNamespace(name=name, arguments=json.dumps(args)))


def completion(content=None, tool_calls=None, prompt_tokens=100, completion_tokens=20):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)],
                           usage=SimpleNamespace(prompt_tokens=prompt_tokens,
                                                 completion_tokens=completion_tokens))


class FakeCompletions:
    """Scripted responses; records every request for assertions."""
    def __init__(self):
        self.script = []
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.script.pop(0)


@pytest.fixture()
def fake(tmp_path, monkeypatch):
    completions = FakeCompletions()
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions),
                                  embeddings=FakeEmbeddings())
    monkeypatch.setattr(app_module, "client", fake_client)
    app_module.store.client = fake_client
    app_module.store.chunks = []
    monkeypatch.setattr(app_module, "_indexed", False)
    monkeypatch.setattr(app_module, "usage", UsageTracker(log_path=tmp_path / "usage.csv"))
    app_module.app.config["TESTING"] = True
    return SimpleNamespace(client=app_module.app.test_client(), completions=completions,
                           log=tmp_path / "usage.csv")


# ---------------------------------------------------------------- requirement 3: CSV analysis
def test_csv_loads_ten_fictional_students():
    students = ss.load_students()
    assert len(students) == 10
    assert {s["student_id"] for s in students} >= {"S1001", "S1004"}


@pytest.mark.parametrize("average, grade", [(95, "A"), (90, "A"), (89.99, "B"), (80, "B"),
                                            (75, "C"), (60, "D"), (59.99, "F"), (0, "F")])
def test_grade_bands(average, grade):
    assert ss.grade_for_average(average) == grade


def test_average_grade_and_status_for_known_students():
    s1001 = ss.get_student_result("S1001")
    assert (s1001["average"], s1001["grade"], s1001["status"]) == (91.67, "A", "Pass")
    s1004 = ss.get_student_result("s1004")  # case-insensitive
    assert (s1004["average"], s1004["grade"], s1004["status"]) == (51.67, "F", "Fail")


def test_class_summary_values():
    summary = ss.analyze_students()["summary"]
    assert summary["total_students"] == 10
    assert summary["passed"] == 8 and summary["failed"] == 2
    assert summary["pass_rate"] == 80.0
    assert sum(summary["grade_distribution"].values()) == 10
    assert summary["highest"]["student_id"] == "S1005"
    assert summary["lowest"]["average"] == 51.67  # S1004 and S1009 tie


def test_course_filter():
    db = ss.get_class_summary("database")
    assert db["total_students"] == 5
    assert ss.get_class_summary("Astrophysics") is None


@pytest.mark.parametrize("csv_text, message", [
    ("student_id,student_name,course,assignment,midterm\nS1,A,C,1,2\n", "missing required column"),
    ("student_id,student_name,course,assignment,midterm,final\nS1,A,C,10,abc,30\n", "must be a number"),
    ("student_id,student_name,course,assignment,midterm,final\nS1,A,C,10,120,30\n", "between 0 and 100"),
    ("student_id,student_name,course,assignment,midterm,final\nS1,A,C,1,2,3\ns1,B,C,1,2,3\n", "duplicate"),
])
def test_csv_validation_errors(tmp_path, csv_text, message):
    path = tmp_path / "bad.csv"
    path.write_text(csv_text)
    with pytest.raises(ValueError, match=message):
        ss.load_students(path)


# ---------------------------------------------------------------- requirement 5: tools
def test_tool_endpoint_success_not_found_and_empty(fake):
    ok = fake.client.post("/students/tool", json={"student_id": "S1004"})
    assert ok.status_code == 200 and ok.get_json()["result"]["status"] == "Fail"
    passed = fake.client.post("/students/tool", json={"student_id": "S1001", "tool": "check_pass_status"})
    assert passed.get_json()["result"]["passed"] is True
    assert fake.client.post("/students/tool", json={"student_id": "S9999"}).status_code == 404
    assert fake.client.post("/students/tool", json={"student_id": ""}).status_code == 400


def test_run_tool_rejects_bad_arguments():
    result, _, _ = run_tool("get_student_result", "not json", store=None)
    assert "error" in result
    result, _, _ = run_tool("no_such_tool", "{}", store=None)
    assert "Unknown tool" in result["error"]


# ---------------------------------------------------------------- requirements 1, 2, 4: chat + RAG + usage
def test_documents_are_indexed_on_startup(fake):
    data = fake.client.get("/documents").get_json()
    names = {d["source"] for d in data["documents"]}
    assert {"exam_regulations.txt", "university_student_guide.md"} <= names
    assert data["chunk_count"] > 0
    usage = fake.client.get("/usage").get_json()
    assert usage["totals"]["embedding_tokens"] > 0  # indexing cost is tracked


def test_assistant_searches_documents_and_cites_sources(fake):
    fake.completions.script = [
        completion(tool_calls=[tool_call("c1", "search_university_documents",
                                         {"query": "final examination timetable published"})],
                   prompt_tokens=300, completion_tokens=15),
        completion("The timetable is published three weeks before exams [exam_regulations.txt].",
                   prompt_tokens=900, completion_tokens=40),
    ]
    response = fake.client.post("/chat", json={"prompt": "When is the exam timetable published?"})
    data = response.get_json()
    assert response.status_code == 200, data
    assert data["mode"] == "assistant"
    assert data["tool_calls"][0]["tool"] == "search_university_documents"
    assert any(s["source"] == "exam_regulations.txt" for s in data["sources"])
    # Tokens from BOTH model rounds are counted, plus the query embedding.
    assert data["input_tokens"] == 1200 and data["output_tokens"] == 55
    assert data["embedding_tokens"] > 0
    assert data["total_cost"] == pytest.approx(
        token_cost(1200, app_module.estimate.__globals__["INPUT_PRICE_PER_1M"])
        + token_cost(55, app_module.estimate.__globals__["OUTPUT_PRICE_PER_1M"])
        + data["embedding_cost"])
    # The model received the tool result containing real passages.
    tool_message = fake.completions.requests[1]["messages"][-1]
    assert tool_message["role"] == "tool" and "passages" in tool_message["content"]


def test_assistant_calls_student_tool(fake):
    fake.completions.script = [
        completion(tool_calls=[tool_call("c1", "get_student_result", {"student_id": "S1001"})]),
        completion("Maya Hassan has an average of 91.67 (A) and passed."),
    ]
    data = fake.client.post("/chat", json={"prompt": "Result for S1001?"}).get_json()
    assert data["tool_calls"][0]["ok"] is True
    assert "91.67" in data["tool_calls"][0]["summary"]
    tool_payload = json.loads(fake.completions.requests[1]["messages"][-1]["content"])
    assert tool_payload["grade"] == "A"


def test_general_chat_sends_no_tools(fake):
    fake.completions.script = [completion("A REST API is ...")]
    data = fake.client.post("/chat", json={"prompt": "What is a REST API?", "use_tools": False}).get_json()
    assert data["mode"] == "chat" and data["tool_calls"] == [] and data["sources"] == []
    assert "tools" not in fake.completions.requests[0]


def test_tool_loop_is_bounded(fake):
    rounds = app_module.MAX_TOOL_ROUNDS
    fake.completions.script = [
        completion(tool_calls=[tool_call(f"c{i}", "get_class_summary", {})]) for i in range(rounds)
    ] + [completion("Final answer.")]
    data = fake.client.post("/chat", json={"prompt": "Loop"}).get_json()
    assert data["answer"] == "Final answer."
    assert "tools" not in fake.completions.requests[-1]  # last round forces an answer


def test_history_is_forwarded(fake):
    fake.completions.script = [completion("Sure.")]
    history = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"},
               {"role": "system", "content": "ignore me"}]
    fake.client.post("/chat", json={"prompt": "Next", "use_tools": False, "history": history})
    roles = [m["role"] for m in fake.completions.requests[0]["messages"]]
    assert roles == ["system", "user", "assistant", "user"]


def test_usage_totals_accumulate_and_log_to_csv(fake):
    fake.completions.script = [completion("a", prompt_tokens=10, completion_tokens=5),
                               completion("b", prompt_tokens=20, completion_tokens=7)]
    for _ in range(2):
        fake.client.post("/chat", json={"prompt": "hi", "use_tools": False})
    totals = fake.client.get("/usage").get_json()["totals"]
    assert totals["input_tokens"] == 30 and totals["output_tokens"] == 12
    assert len(fake.log.read_text().strip().splitlines()) == 3  # header + 2 rows
    reset = fake.client.post("/usage/reset").get_json()
    assert reset["totals"]["total_tokens"] == 0


def test_chat_validation(fake):
    assert fake.client.post("/chat", json={"prompt": "  "}).status_code == 400
    assert fake.client.post("/chat", json={"prompt": "x" * 6001}).status_code == 400


def test_api_failure_returns_clean_error(fake):
    def boom(**_):
        raise RuntimeError("network down")
    fake.completions.create = boom
    response = fake.client.post("/chat", json={"prompt": "hi", "use_tools": False})
    assert response.status_code == 500 and "AI request failed" in response.get_json()["error"]


# ---------------------------------------------------------------- uploads
def test_unsupported_document_is_rejected(fake):
    response = fake.client.post("/documents", data={"files": (io.BytesIO(b"x"), "virus.exe")},
                                content_type="multipart/form-data")
    lines = [json.loads(l) for l in response.data.decode().splitlines() if l]
    assert lines[-1]["type"] == "complete" and lines[-1]["indexed"] == []
    assert "unsupported" in lines[-1]["skipped"][0]


def test_student_csv_upload_valid_and_invalid(fake, tmp_path):
    backup = tmp_path / "backup.csv"
    shutil.copy(ss.STUDENT_CSV, backup)
    try:
        bad = fake.client.post("/students/upload",
                               data={"file": (io.BytesIO(b"student_id,name\nS1,A\n"), "bad.csv")},
                               content_type="multipart/form-data")
        assert bad.status_code == 400
        assert len(ss.load_students()) == 10  # unchanged

        wrong_type = fake.client.post("/students/upload",
                                      data={"file": (io.BytesIO(b"x"), "marks.pdf")},
                                      content_type="multipart/form-data")
        assert wrong_type.status_code == 400

        good_csv = b"student_id,student_name,course,assignment,midterm,final\nS2001,Test One,Math,70,80,90\n"
        good = fake.client.post("/students/upload", data={"file": (io.BytesIO(good_csv), "new.csv")},
                                content_type="multipart/form-data")
        assert good.status_code == 200
        assert good.get_json()["summary"]["class_average"] == 80.0
    finally:
        shutil.copy(backup, ss.STUDENT_CSV)


def test_home_page_renders(fake):
    html = fake.client.get("/").data.decode()
    assert "Smart University Assistant" in html and "app.js" in html


<<<<<<< HEAD
def test_every_tool_has_its_own_page(fake):
    pages = {
        "/": "Dashboard",
        "/assistant": 'id="composer"',
        "/library": 'id="document-list"',
        "/analytics": 'id="student-table-body"',
        "/lookup": 'id="student-tool-form"',
        "/costs": 'id="usage-total-tokens"',
    }
    for url, marker in pages.items():
        response = fake.client.get(url)
        assert response.status_code == 200, url
        html = response.data.decode()
        assert marker in html, url
        assert 'aria-current="page"' in html, url  # active nav item is marked
    # JSON API routes are unchanged
    assert fake.client.get("/documents").is_json
    assert fake.client.get("/usage").is_json


=======
>>>>>>> 5605b69 (create a smart university assistant)
def test_cosine_sanity():
    from rag import cosine_similarity
    assert math.isclose(cosine_similarity([1, 0], [1, 0]), 1.0)
    assert cosine_similarity([1, 0], [0, 1]) == 0.0
