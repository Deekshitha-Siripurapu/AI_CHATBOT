import os
import json
import logging
from bson import ObjectId
from openai import OpenAI
from app.config import get_config
from app.models.message import Message
from app.models.chat import Chat
from app.models.memory import Memory
from app.models.settings import Settings
from app.database.connection import get_db
from app.utils.token_counter import estimate_tokens, estimate_cost

logger = logging.getLogger("openrouter")

# List of models and descriptions
SUPPORTED_MODELS = [
    {"id": "google/gemini-flash-1.5", "name": "Gemini 1.5 Flash (Google)", "class": "Gemini", "speed": "Very Fast", "cost": "Very Low"},
    {"id": "google/gemini-pro-1.5", "name": "Gemini 1.5 Pro (Google)", "class": "Gemini", "speed": "Medium", "cost": "Medium"},
    {"id": "openai/gpt-4o-mini", "name": "GPT-4o Mini (OpenAI)", "class": "GPT", "speed": "Fast", "cost": "Low"},
    {"id": "openai/gpt-4o", "name": "GPT-4o (OpenAI)", "class": "GPT", "speed": "Fast", "cost": "High"},
    {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet (Anthropic)", "class": "Claude", "speed": "Fast", "cost": "High"},
    {"id": "anthropic/claude-3-haiku", "name": "Claude 3 Haiku (Anthropic)", "class": "Claude", "speed": "Very Fast", "cost": "Low"},
    {"id": "deepseek/deepseek-chat", "name": "DeepSeek V3", "class": "DeepSeek", "speed": "Medium", "cost": "Very Low"},
    {"id": "meta-llama/llama-3-70b-instruct", "name": "Llama 3 70B (Meta)", "class": "Llama", "speed": "Fast", "cost": "Medium"},
    {"id": "qwen/qwen-2.5-72b-instruct", "name": "Qwen 2.5 72B (Alibaba)", "class": "Qwen", "speed": "Medium", "cost": "Medium"},
    {"id": "mistralai/mistral-large", "name": "Mistral Large (Mistral)", "class": "Mistral", "speed": "Medium", "cost": "High"}
]

# Fallbacks in case primary API models fail
MODEL_FALLBACKS = {
    "anthropic/claude-3.5-sonnet": "openai/gpt-4o",
    "openai/gpt-4o": "google/gemini-pro-1.5",
    "google/gemini-pro-1.5": "openai/gpt-4o-mini",
    "openai/gpt-4o-mini": "google/gemini-flash-1.5",
    "google/gemini-flash-1.5": "deepseek/deepseek-chat",
    "anthropic/claude-3-haiku": "openai/gpt-4o-mini",
    "deepseek/deepseek-chat": "google/gemini-flash-1.5",
    "meta-llama/llama-3-70b-instruct": "qwen/qwen-2.5-72b-instruct",
    "qwen/qwen-2.5-72b-instruct": "meta-llama/llama-3-70b-instruct",
    "mistralai/mistral-large": "openai/gpt-4o"
}

def get_openai_client():
    """Build OpenAI SDK client configured for OpenRouter."""
    config = get_config()
    return OpenAI(
        api_key=config.OPENROUTER_API_KEY,
        base_url=config.OPENROUTER_BASE_URL
    )

def compile_context(chat, user_id):
    """Compile custom memories and global configurations into a system prompt."""
    settings = Settings.get_by_user_id(user_id)
    
    # 1. Start with base system prompt
    base_prompt = chat.system_prompt or "You are AI Assistant, a helpful, professional, and advanced AI assistant."
    
    # 2. Add memories if enabled
    if settings.memory_enabled:
        memories = Memory.get_user_memories(user_id)
        if memories:
            memory_block = "\n\nUser Profile & Memory (tailor your answers based on this facts):\n"
            for m in memories:
                memory_block += f"- {m.content}\n"
            base_prompt += memory_block
            
    return base_prompt

def stream_chat(chat_id, user_id, user_message_id, assistant_message_id, model_name=None):
    """Generates server-sent event (SSE) chunks from OpenRouter."""
    client = get_openai_client()
    
    # Fetch chat and messages
    chat = Chat.get_by_id(chat_id)
    if not chat:
        yield f"data: {json.dumps({'error': 'Chat session not found'})}\n\n"
        return

    assistant_message = Message.get_by_id(assistant_message_id)
    if not assistant_message:
        assistant_message = Message(
            chat_id=chat_id,
            role="assistant",
            content="[AI response is being generated...]",
            model_used=model_name
        )
        assistant_message.save()
        
    db_messages = Message.get_by_chat_id(chat_id)
    
    # Resolve preferred model
    if not model_name:
        settings = Settings.get_by_user_id(user_id)
        model_name = chat.model or settings.preferred_model
        
    # Get configuration parameters
    settings = Settings.get_by_user_id(user_id)
    temp = settings.temperature
    
    # Compile messages context
    system_instruction = compile_context(chat, user_id)
    
    # Format messages payload
    api_messages = [{"role": "system", "content": system_instruction}]
    
    # Append chat history (context window optimization)
    # Typically, keep the last 20 messages for prompt relevance and latency control
    recent_history = db_messages[-20:] if len(db_messages) > 20 else db_messages
    
    db = get_db()
    for msg in recent_history:
        # Skip the current assistant placeholder if it is still present in the chat history
        if msg.role == "assistant" and msg.id == assistant_message_id:
            continue

        msg_content = msg.content
        
        # If there are file attachments, resolve their contents and attach to user message
        if msg.role == "user" and getattr(msg, "attachments", None):
            attachment_contexts = []
            for att in msg.attachments:
                file_id = att.get("id") or att.get("file_id")
                if file_id:
                    try:
                        file_doc = db.files.find_one({"_id": ObjectId(file_id)})
                        if file_doc and file_doc.get("extracted_text"):
                            attachment_contexts.append(
                                f"\n\n[Attached Document: {file_doc['filename']}]\n"
                                f"--- START OF FILE CONTENT ---\n"
                                f"{file_doc['extracted_text']}\n"
                                f"--- END OF FILE CONTENT ---"
                            )
                    except Exception as e:
                        logger.error(f"Error loading attachment context: {e}")
            if attachment_contexts:
                msg_content = msg_content + "".join(attachment_contexts)

        api_messages.append({
            "role": msg.role,
            "content": msg_content
        })
        
    logger.info(f"Initiating stream with model: {model_name} for chat_id: {chat_id}")
    
    # Try calling OpenRouter with fallbacks
    response_stream = None
    active_model = model_name
    attempts = 0
    
    while attempts < 3:
        try:
            response_stream = client.chat.completions.create(
                model=active_model,
                messages=api_messages,
                temperature=temp,
                stream=True,
                extra_headers={
                    "HTTP-Referer": "http://127.0.0.1:5000",
                    "X-Title": "Antigravity Premium Assistant"
                }
            )
            break
        except Exception as e:
            logger.warning(f"Error invoking model {active_model}: {e}")
            attempts += 1
            if active_model in MODEL_FALLBACKS:
                active_model = MODEL_FALLBACKS[active_model]
                logger.info(f"Falling back to model: {active_model}")
            else:
                break
                
    if not response_stream:
        yield f"data: {json.dumps({'error': 'Failed to communicate with AI provider'})}\n\n"
        return

    # Keep track of generated tokens
    accumulated_content = []
    
    try:
        for chunk in response_stream:
            if len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                token = delta.content or ""
                if token:
                    accumulated_content.append(token)
                    yield f"data: {json.dumps({'token': token})}\n\n"
    except Exception as e:
        logger.error(f"Error while streaming AI response: {e}", exc_info=True)
        partial_content = "".join(accumulated_content).strip()
        if partial_content:
            assistant_message.content = f"{partial_content}\n\n[Response generation was interrupted. Please regenerate to complete the answer.]"
        else:
            assistant_message.content = "[Response generation failed. Please regenerate to try again.]"
        assistant_message.token_count = estimate_tokens(assistant_message.content)
        assistant_message.cost = 0.0
        assistant_message.model_used = active_model
        assistant_message.save()
        yield f"data: {json.dumps({'error': 'Response generation interrupted. Please regenerate.'})}\n\n"
        return

    # Save the assistant response to DB
    assistant_content = "".join(accumulated_content)
    if not assistant_content.strip():
        assistant_content = "[The assistant returned an empty response. Please regenerate to try again.]"
    
    # Calculate costs
    prompt_text = "".join([m["content"] for m in api_messages])
    prompt_tokens = estimate_tokens(prompt_text)
    completion_tokens = estimate_tokens(assistant_content)
    estimated_cost_val = estimate_cost(active_model, prompt_tokens, completion_tokens)
    
    assistant_message.content = assistant_content
    assistant_message.token_count = prompt_tokens + completion_tokens
    assistant_message.cost = estimated_cost_val
    assistant_message.model_used = active_model
    assistant_message.save()
    chat.save()
    
    # Yield final metrics and stop signal
    yield f"data: {json.dumps({'done': True, 'cost': estimated_cost_val, 'model': active_model})}\n\n"