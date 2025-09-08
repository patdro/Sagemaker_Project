import os
OPENAI_API_KEY = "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"

def set_environment():
    variable_dict = globals().items()
    for key,value in variable_dict:
        if "API" in key or "ID" in key:
            os.environ[key] = value