from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import json
import re

llm = ChatOpenAI(
    model="gpt-4o-mini", 
    temperature=0,
    model_kwargs={"response_format": {"type": "json_object"}}
)

PROMPT = """
You are a biomedical equipment risk assessment AI.

Context:
- Device: X-ray machine
- Component: Anode
- Safe temp < 20°C
- Warning: 20–25°C
- Critical: >25°C

Machine state:
{machine_state}

Return STRICT JSON:
- risk_level: LOW | MEDIUM | HIGH
- explanation
- recommended_action
"""


def assess_risk(machine_state):
    prompt = ChatPromptTemplate.from_template(PROMPT)
    response = llm.invoke(
        prompt.format(machine_state=json.dumps(machine_state))
    )
    return json.loads(response.content)

    """ # Extract JSON from response
    content = response.content.strip()
    
    # Remove markdown code blocks if present
    if "```" in content:
        match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
        if match:
            content = match.group(1)
        else:
            content = re.sub(r'```(?:json)?', '', content).strip()
    
    # Try to find JSON object in the content
    start_idx = content.find("{")
    end_idx = content.rfind("}") + 1
    
    if start_idx != -1 and end_idx > start_idx:
        content = content[start_idx:end_idx]
    
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse JSON. Raw response:")
        print(response.content)
        print(f"\n❌ Error: {e}")
        raise """

""" from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

def assess_risk(machine_state: dict) -> str:
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0
    )

    prompt = ChatPromptTemplate.from_template("""
"""  You are a hospital equipment risk analysis AI agent.

    Given this X-ray machine state:
    {machine_state}

    - Classify risk as LOW, MEDIUM, or HIGH
    - Explain the reasoning clearly for a demo audience """
""")

    response = llm.invoke(
        prompt.format(machine_state=machine_state)
    )
    

    return response.content """