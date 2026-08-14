from langchain.chat_models import init_chat_model
import dotenv

dotenv.load_dotenv(override=True)

model = init_chat_model(
    model_provider='openai',
    model = 'gpt-5.5'
)


