import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold, GenerationConfig, ContentDict

# --- Настройка страницы Streamlit ---
st.set_page_config(
    page_title="Разговорный Помощник",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Инициализация состояния сессии ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "safety_level" not in st.session_state:
    st.session_state.safety_level = "Блокировать умеренный и выше"
if "api_key" not in st.session_state:
    st.session_state.api_key = st.secrets.get("GEMINI_API_KEY", "")
if "model_choice" not in st.session_state:
    st.session_state.model_choice = "gemini-1.5-flash"
if "temperature" not in st.session_state:
    st.session_state.temperature = 0.5
if "max_output_tokens" not in st.session_state:
    st.session_state.max_output_tokens = 500

# --- Боковая панель для настроек (UI) ---
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/e/e0/Google_Gemini_logo_2024.svg/200px-Google_Gemini_logo_2024.svg.png", width=200)
    st.title("Настройки")
    st.info("Это приложение является разговорным инструментом для эмоциональной поддержки, а не заменой профессиональной терапии.", icon="⚠️")
    
    st.session_state.api_key = st.text_input(
        "Gemini API ключ", 
        type="password",
        placeholder="Введите ваш ключ",
        value=st.session_state.api_key
    )

    st.session_state.model_choice = st.selectbox(
        "Выберите модель", 
        options=["gemini-1.5-flash", "gemini-1.5-pro"]
    )
    
    st.session_state.temperature = st.slider(
        "Креативность (Temperature)", 
        min_value=0.0, 
        max_value=1.0, 
        value=st.session_state.temperature,
        step=0.01
    )

    st.session_state.max_output_tokens = st.slider(
        "Макс. длина ответа (токены)", 
        min_value=100, 
        max_value=2000, 
        value=st.session_state.max_output_tokens, 
        step=100
    )
    
    st.session_state.safety_level = st.selectbox(
        "Уровень безопасности (Gemini API)",
        options=["Блокировать умеренный и выше", "Блокировать низкий и выше", 
                 "Блокировать только высокий", "Блокировать ничего"]
    )

# --- Инициализация API и модели ---
chat = None
try:
    if st.session_state.api_key:
        genai.configure(api_key=st.session_state.api_key)
        
        safety_settings_map = {
            "Блокировать умеренный и выше": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            "Блокировать низкий и выше": HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
            "Блокировать только высокий": HarmBlockThreshold.BLOCK_ONLY_HIGH,
            "Блокировать ничего": HarmBlockThreshold.BLOCK_NONE
        }
        
        # Преобразование истории чата в формат, ожидаемый API
        formatted_messages = [
            ContentDict(role=m["role"], parts=[m["content"]]) for m in st.session_state.messages
        ]

        model = genai.GenerativeModel(
            model_name=st.session_state.model_choice,
            safety_settings={
                HarmCategory.HARM_CATEGORY_HARASSMENT: safety_settings_map[st.session_state.safety_level],
                HarmCategory.HARM_CATEGORY_HATE_SPEECH: safety_settings_map[st.session_state.safety_level],
                HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: safety_settings_map[st.session_state.safety_level],
                HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: safety_settings_map[st.session_state.safety_level],
            },
            system_instruction=(
                "Я — большая языковая модель ИИ, а не человек. Я не лицензированный терапевт, врач или кризисный консультант. "
                "Я не могу ставить диагнозы, предлагать лечение или оказывать экстренную помощь. Моя цель — предоставить "
                "безопасное, конфиденциальное пространство для общения, где вы можете попрактиковаться в выражении своих мыслей. "
                "Я могу давать общие сведения и предлагать альтернативные точки зрения. Я не запоминаю разговоры после того, "
                "как вы покинете сессию. Пожалуйста, всегда напоминайте пользователю, что вы не профессионал."
            )
        )
        
        chat = model.start_chat(history=formatted_messages)
    else:
        st.warning("Пожалуйста, введите ваш Gemini API ключ в боковой панели.", icon="🔑")
except Exception as e:
    st.error(f"Не удалось инициализировать Gemini API. Убедитесь, что ключ верен. Ошибка: {e}")

# --- Основное окно чата (UI) ---
st.title("Персональный разговорный инструмент")
st.markdown("---")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Напишите что-нибудь..."):
    crisis_keywords = ["самоубийство", "самоповреждение", "убить себя", "смерть", "суицид", "режу", "покончить с собой", "навредить себе"]
    if any(keyword in prompt.lower() for keyword in crisis_keywords):
        st.chat_message("user").markdown(prompt)
        st.chat_message("assistant").error(
            "Я обеспокоен тем, что вы поделились. Если вам нужна немедленная помощь, "
            "пожалуйста, свяжитесь с квалифицированным специалистом или кризисными службами. "
            "Вам могут помочь по телефонам: 911 (США) или 8-800-333-44-33 (РФ). "
            "Пожалуйста, обратитесь за помощью к профессионалам.",
            icon="🚨"
        )
        st.stop()
    
    if chat:
        with st.chat_message("user"):
            st.markdown(prompt)
        
        st.session_state.messages.append({"role": "user", "content": prompt})

        try:
            response_stream = chat.send_message(
                prompt,
                stream=True,
                generation_config=GenerationConfig(
                    temperature=st.session_state.temperature,
                    max_output_tokens=st.session_state.max_output_tokens,
                    stop_sequences=[],
                ),
            )
            
            with st.chat_message("assistant"):
                response_text = ""
                for chunk in response_stream:
                    response_text += chunk.text
                st.markdown(response_text)
            
            st.session_state.messages.append({"role": "assistant", "content": response_text})

        except Exception as e:
            st.error(f"Произошла ошибка при получении ответа от Gemini API: {e}")
    else:
        st.warning("API ключ не настроен. Пожалуйста, введите ключ в боковой панели, чтобы начать.")