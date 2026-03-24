import re


def get_alphanumeric_value(value: str):
    return re.sub("[^A-Za-z0-9 ]", "", value)


## TODO: Should be moved to clara-ai sdk
def extract_json_string(content: str) -> str | None:
    """
    Extracts json from string and returns json string.
    Returns `None` if no valid json found.
    """
    json_start_index = content.find("{")
    json_end_index = content.rfind("}") if json_start_index != -1 else -1
    if json_start_index != -1 and json_end_index != -1:
        return content[json_start_index : json_end_index + 1]

