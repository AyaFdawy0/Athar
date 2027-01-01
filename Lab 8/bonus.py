"""Manager delegates via Agent.as_tool; unlike gather, scheduling is model-driven."""
from agents import Agent
from lab_starter import MODEL, planner, explainer, writer, study_guardrail, StudyContext

manager = Agent[StudyContext](name='Study Manager', model=MODEL,
    input_guardrails=[study_guardrail],
    tools=[planner.clone(input_guardrails=[]).as_tool(tool_name='make_plan', tool_description='Create exactly three ordered subtopics'),
           explainer.as_tool(tool_name='explain_part', tool_description='Explain one assigned subtopic'),
           writer.as_tool(tool_name='write_notes', tool_description='Combine all three explanations, create quiz and save notes')],
    instructions='Call make_plan first. Call explain_part separately for each of the three planned topics, preferably in parallel when supported. Collect all three explanations in plan order. Call write_notes once with the original topic and all explanations. Confirm completion only after saving.')
