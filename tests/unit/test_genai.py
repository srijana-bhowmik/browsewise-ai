import json

from app.genai.assistant import Answer, answer_question
from app.genai.grounding import ungrounded_numbers
from app.genai.llm import LLMClient
from app.genai.privacy import Pseudonymiser


def test_masking():
    alias = Pseudonymiser(["github.com", "mybank.com"], {"mybank.com"})
    text = alias.mask("me@x.com visits github.com, mybank.com, other.org and https://a.b/c id 123456789")
    for secret in ("me@x.com", "github.com", "mybank.com", "other.org", "a.b/c", "123456789"):
        assert secret not in text
    assert alias.restore("site_1") == "github.com"


def test_grounding():
    assert ungrounded_numbers("site_1 has 42% of visits", {"share": 42.0}) == []
    assert ungrounded_numbers("You made 999 visits", {"visits": 100}) == [999.0]


class FakeLLM(LLMClient):
    def __init__(self, replies):
        super().__init__("http://unused", "fake")
        self.replies, self.sent = list(replies), []

    def _post(self, messages):
        self.sent.append(json.dumps(messages))
        return self.replies.pop(0)


def test_invented_numbers_fall_back_to_template():
    wrong = Answer(facts="You made 9999 visits").model_dump_json()
    llm = FakeLLM(['{"tools": ["overview"]}', wrong, wrong])
    data = {"total_visits": 10, "unique_sites": 2, "active_days": 1, "score": 50}
    answer, mode, _ = answer_question(llm, "summary", [], lambda _: data)
    assert "failed the check" in mode and "9999" not in answer.facts


def test_llm_never_sees_real_domains(service):
    service.load_sample()
    service.llm = FakeLLM(['{"tools": ["top_sites"]}', Answer(facts="site_1 leads.").model_dump_json()])
    result = service.chat("How often do I open youtube.com and github.com?")
    sent = " ".join(service.llm.sent)
    for domain in ("youtube.com", "github.com", "instagram.com", "leetcode.com"):
        assert domain not in sent
    assert "site_" not in result["answer"]


def test_offline_chat_and_report_and_pdf(service):
    service.load_sample()
    for question in ("Which three websites have the most visits?", "Compare weekday and weekend",
                     "Am I watching more entertainment than last month?", "Give me a seven-day plan"):
        assert service.chat(question)["answer"]
    assert len(service.chat_history()) == 8
    result = service.report()
    assert service.report_pdf(result["report"], result["mode"]).startswith(b"%PDF")
    service.delete_data()
    assert service.chat_history() == [] and service.goals() == []


def test_masking_matches_whole_domains_only():
    alias = Pseudonymiser(["x.com"])
    assert alias.mask("dropbox.com and www.x.com.") == "[domain] and site_1."


def test_goal_suggestions_survive_bad_llm_output(service):
    service.load_sample()
    service.add_goal("Entertainment", "at_most", 5)
    service.llm = FakeLLM(["not json", "still not json"])
    result = service.goal_suggestions()
    assert result["suggestions"] and "unavailable" in result["mode"]
