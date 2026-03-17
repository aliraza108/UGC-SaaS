from agents import Runner, Agent, set_default_openai_api, set_tracing_disabled, AsyncOpenAI, set_default_openai_client
from agents import function_tool
api_key = 'AIzaSyCRhMEV0dpTxSVWhy9TDz5843zpcgS2bAA'
MODEL = 'gemini-2.5-flash'
client = AsyncOpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=api_key
)

#Global Config
set_default_openai_api('chat_completions')
set_default_openai_client(client=client)
set_tracing_disabled(True)


agent = Agent(
    name="Agent",
    instructions=""" """,
model=MODEL,
)


result = Runner.run_sync(agent,'hello share latest update on iran isreal war' )
print(result.final_output)

