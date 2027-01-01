import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from pydantic import ValidationError
import lab_starter as lab


def test_exactly_three():
    for count in (2,4):
        with pytest.raises(ValidationError):
            lab.StudyPlan(subtopics=[lab.Topic(title=str(i)) for i in range(count)])
    assert len(lab.StudyPlan(subtopics=[lab.Topic(title=str(i)) for i in range(3)]).subtopics)==3


def test_parallel(monkeypatch):
    async def run():
        started=[]
        ready=asyncio.Event()
        async def fake(agent, prompt):
            started.append(prompt)
            if len(started)==3: ready.set()
            await asyncio.wait_for(ready.wait(), 1)
            return prompt
        monkeypatch.setattr(lab.Runner,'run',fake)
        plan=lab.StudyPlan(subtopics=[lab.Topic(title=str(i)) for i in range(3)])
        assert len(await lab.explain_all('HTTP',plan))==3
    asyncio.run(run())


def test_guardrail(monkeypatch):
    monkeypatch.setattr(lab.Runner,'run',AsyncMock(return_value=SimpleNamespace(final_output=lab.Check(is_study_topic=False,reason='Not educational'))))
    result=asyncio.run(lab.study_guardrail.guardrail_function(None,None,'Buy shoes'))
    assert result.tripwire_triggered
    assert lab.study_guardrail.run_in_parallel is False


def test_save(tmp_path):
    from agents import RunContextWrapper
    notes=lab.StudyNotes(title='HTTP',sections=[lab.Section(title=str(i),explanation='Example') for i in range(3)],quiz=[lab.Question(question='Why?',answer='Because.') for i in range(3)])
    ctx=RunContextWrapper(context=lab.StudyContext(tmp_path))
    asyncio.run(lab.save_notes.on_invoke_tool(ctx, __import__('json').dumps({'notes':notes.model_dump()})))
    assert (tmp_path/'notes.md').read_text()==notes.markdown()
    assert ctx.context.saved==notes


def test_memory(tmp_path):
    async def run():
        from agents import SQLiteSession
        path=str(tmp_path/'memory.db')
        first=SQLiteSession('test',path)
        await first.add_items([{'role':'user','content':'HTTP notes'}])
        second=SQLiteSession('test',path)
        assert (await second.get_items())[0]['content']=='HTTP notes'
    asyncio.run(run())
