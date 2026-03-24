import os

# Set default environment variable to avoid KeyError in autodoc modules.
os.environ.setdefault("ENVIRONMENT", "local")
import sys

# Adjust sys.path so that the top-level folder is included for module imports.
sys.path.insert(0, os.path.abspath(".."))  # for clara_api_server package (inside the root)
sys.path.insert(0, os.path.abspath(os.path.join("..", "knowledgebase_index_scripts")))
sys.path.insert(0, os.path.abspath(os.path.join("..", "packages")))
# sys.path.insert(0, os.path.abspath(os.path.join("..", "src")))
# sys.path.insert(0, os.path.abspath(os.path.join("..", "tests")))
sys.path.insert(0, os.path.abspath(".."))  # ensures 'clara_api_server' is imported

# Patch the env_config module so that app_config is valid.
from types import SimpleNamespace

from rag_app.configs import env_config

if not getattr(env_config, "app_config", None):
    env_config.app_config = SimpleNamespace(
        STATUS_SERVICE_URL="http://dummy-status",
        API_SERVICE_URL="http://dummy-api",
        OAUTH_CONFIG={
            "client_id": "dummy-client",
            "tenant_id": "dummy-tenant",
            "authority": "dummy-authority"
        }
    )
else:
    if not getattr(env_config.app_config, "STATUS_SERVICE_URL", None):
        env_config.app_config.STATUS_SERVICE_URL = "http://dummy-status"
    if not getattr(env_config.app_config, "API_SERVICE_URL", None):
        env_config.app_config.API_SERVICE_URL = "http://dummy-api"
    if not getattr(env_config.app_config, "OAUTH_CONFIG", None):
        env_config.app_config.OAUTH_CONFIG = {
            "client_id": "dummy-client",
            "tenant_id": "dummy-tenant",
            "authority": "dummy-authority"
        }

# Now import app_config from the patched module
app_config = env_config.app_config

# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'clara-ai-library'
copyright = '2025, Maysam Mansor'
author = 'Maysam Mansor'
release = '5/1/2025'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx_autodoc_typehints',
]
# Add the egg-info to autodoc_mock_imports so it is not imported
autodoc_mock_imports = [
    'clara_api_server.egg-info',
    'clara_ai.api_utils.cli_utils.ray_support',
    'kpmg_app_cli',
    'clara_ai_sdk_api_utils',
    'workflow_helpers.bump_version_helper'  # keep this if needed
]

templates_path = ['_templates']
# Optionally, exclude tests if they aren’t needed:
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

language = 'en'

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']

# Add a docstring processing hook to remove merge conflict markers.
import re


def remove_conflict_markers(app, what, name, obj, options, lines):
    cleaned = []
    conflict_hash_re = re.compile(r'^[0-9a-f]{40}$')
    for line in lines:
        stripped = line.strip()
        if (stripped.startswith("<<<<<<<") or
            stripped.startswith("=======") or
            stripped.startswith(">>>>>>>") or
            stripped == "HEAD" or
            conflict_hash_re.match(stripped)):
            continue
        cleaned.append(line)
    lines[:] = cleaned

def setup(app):
    app.connect("autodoc-process-docstring", remove_conflict_markers)

# At the end of your configuration, add or update these settings:
nitpicky = False

suppress_warnings = [
    'misc.highlight_language',
    'autodoc.unexpected_value',
    'docutils.SECTION_HEADER_UNDERLINE',
    'docutils.FIELD_LIST',
    'docutils.INLINE_LITERAL',
    'docutils.literal',
    'docutils.block_quote',
    'docutils.definition_list',
    # add any additional warning categories as needed
]
