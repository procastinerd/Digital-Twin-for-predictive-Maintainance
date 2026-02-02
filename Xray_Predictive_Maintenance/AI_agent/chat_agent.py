from langchain_openai  import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

PROMPT = """
You are a helpful hospital equipment AI assistant.

Explain the situation clearly to a technician.

Context:
- Machine state: {machine_state}
- Risk assessment: {assessment}

Answer conversationally.
"""

def explain_to_user(machine_state, assessment):
    prompt = ChatPromptTemplate.from_template(PROMPT)
    response = llm.invoke(
        prompt.format(
            machine_state=machine_state,
            assessment=assessment
        )
    )
    return response.content
