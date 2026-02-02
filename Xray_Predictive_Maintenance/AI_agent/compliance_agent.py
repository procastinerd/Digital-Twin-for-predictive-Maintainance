from langchain_openai  import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

PROMPT = """
You are a MedTech compliance documentation assistant.

Rules:
- Do NOT diagnose patients
- Focus on equipment safety
- Language must be audit-ready
- Align with ISO 13485 & FDA QMS style

Input:
- Machine state: {machine_state}
- Risk assessment: {assessment}

Generate:
- compliance_summary
- audit_notes
"""

def generate_compliance_report(machine_state, assessment):
    prompt = ChatPromptTemplate.from_template(PROMPT)
    response = llm.invoke(
        prompt.format(
            machine_state=machine_state,
            assessment=assessment
        )
    )
    return response.content
