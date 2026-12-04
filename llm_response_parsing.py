import json
 
def remove_markdown_code_fences(response_text):
    # strip json wrapper if model added one
    response_text = response_text.strip()
 
    if not response_text.startswith("```"):
        return response_text
 
    lines = response_text.splitlines()
 
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
 
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
 
    return "\n".join(lines).strip()
 
 
def parse_first_json_object_from_model_text(response_text):
    """Return the first JSON object in a model's text response.
 
    Raise ValueError if the text is empty, is not valid JSON, or the
    first JSON value is not an object.
    """
    if not isinstance(response_text, str) or not response_text.strip():
        raise ValueError("The model returned no text response.")
 
    cleaned_response_text = remove_markdown_code_fences(response_text)
    parsed_value, _ = json.JSONDecoder().raw_decode(cleaned_response_text)
 
    if not isinstance(parsed_value, dict):
        raise ValueError("The model response must be a JSON object.")
 
    return parsed_value
 
