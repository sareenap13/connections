import os
 
# The agent modules create API clients when they are imported, and the
# OpenAI client refuses to start without a key. Tests never call a real
# model, so placeholder keys are good. setdefault leaves real keys alone
# if they are already set.
os.environ.setdefault("ANTHROPIC_API_KEY", "placeholder-key-for-tests")
os.environ.setdefault("OPENAI_API_KEY", "placeholder-key-for-tests")