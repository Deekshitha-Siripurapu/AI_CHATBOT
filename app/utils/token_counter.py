def estimate_tokens(text):
    """
    Lightweight, fast estimation of token count for billing/cost approximations.
    Uses typical English token heuristic (~4 characters per token or ~0.75 words per token).
    """
    if not text:
        return 0
    
    char_count = len(text)
    word_count = len(text.split())
    
    # Heuristic blend: average of character-based and word-based count
    est_by_chars = char_count / 4.0
    est_by_words = word_count / 0.75
    
    # Return average, rounded up
    return max(1, int((est_by_chars + est_by_words) / 2.0))

def estimate_cost(model_name, prompt_tokens, completion_tokens):
    """
    Estimates session credit cost based on standard model pricing on OpenRouter.
    Prices are per 1M tokens.
    """
    # Pricing directory: (Prompt Cost per 1M, Completion Cost per 1M)
    pricing = {
        "google/gemini-flash-1.5": (0.075, 0.30),
        "google/gemini-pro-1.5": (1.25, 5.00),
        "openai/gpt-4o-mini": (0.15, 0.60),
        "openai/gpt-4o": (5.00, 15.00),
        "anthropic/claude-3.5-sonnet": (3.00, 15.00),
        "anthropic/claude-3-haiku": (0.25, 1.25),
        "deepseek/deepseek-chat": (0.14, 0.28),
        "meta-llama/llama-3-70b-instruct": (0.52, 0.75),
        "qwen/qwen-2.5-72b-instruct": (0.40, 0.40),
        "mistralai/mistral-large": (2.00, 6.00)
    }
    
    # Default fallback pricing (similar to Claude Haiku/GPT-4o-mini average)
    default_pricing = (0.20, 0.80)
    
    prompt_rate, completion_rate = pricing.get(model_name, default_pricing)
    
    cost = ((prompt_tokens / 1_000_000.0) * prompt_rate) + ((completion_tokens / 1_000_000.0) * completion_rate)
    return round(cost, 6)
