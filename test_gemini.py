from utils.llm_config import get_llm

llm = get_llm()

response = llm.invoke(
    "Return a JSON object with name='Ismail' and skills=['Python', 'SQL']."
)

print(response.content)