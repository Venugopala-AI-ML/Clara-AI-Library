## Setting Up Your Development Environment

Follow these steps to set up your development environment for working on the **RagApp** and **SDK applications**:

### 1. Clone the Repository
Clone the repository to your local machine:
```sh
git clone https://github.com/kpmg-global-audit-emu/Clara-AI-Library
```

### 2. Create a Virtual Environment
It is recommended to create a virtual environment outside of the repository directory tree. Use the following command:
```sh
python -m venv <path_to_virtual_environment>
```
Activate the virtual environment:
- On Windows:
  ```sh
  <path_to_virtual_environment>\Scripts\activate
  ```
- On macOS/Linux:
  ```sh
  source <path_to_virtual_environment>/bin/activate
  ```

### Adding the Environment to VS Code

To set up your development environment in VS Code, follow these steps:

1. **Open the Project in VS Code**:  
    Launch VS Code and open the root directory of the repository.

2. **Select the Python Interpreter**:  
    - Press `Ctrl+Shift+P` (or `Cmd+Shift+P` on macOS) to open the Command Palette.
    - Type and select `Python: Select Interpreter`.
    - Choose the Python interpreter from your virtual environment. If it doesn't appear, click on `Enter interpreter path` and navigate to the Python executable in your virtual environment:
      - On Windows: `<path_to_virtual_environment>\Scripts\python.exe`
      - On macOS/Linux: `<path_to_virtual_environment>/bin/python`

3. **Install VS Code Extensions**:  
    Ensure you have the following extensions installed for a better development experience:
    - [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
    - [Python Debugger](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy)
    - [Python Docstring Highlighter](https://marketplace.visualstudio.com/items?itemName=rodolphebarbanneau.python-docstring-highlighter)
    - [Distributed Ray Debugger](https://marketplace.visualstudio.com/items?itemName=anyscalecompute.ray-distributed-debugger)
    - [Pylance](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
    - [Github Pull Request](https://marketplace.visualstudio.com/items?itemName=GitHub.vscode-pull-request-github)
    - [Github Copilot](https://marketplace.visualstudio.com/items?itemName=GitHub.copilot)
    - [Github Copilot Chat](https://marketplace.visualstudio.com/items?itemName=GitHub.copilot-chat)

    I would recommend installing these as well for highlighting of linter suggestions or auto-formatting.
    - [Ruff](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)
    - [Black](https://marketplace.visualstudio.com/items?itemName=ms-python.black-formatter)
    - [Isort](https://marketplace.visualstudio.com/items?itemName=ms-python.isort)
    - [AutoPep8](https://marketplace.visualstudio.com/items?itemName=ms-python.autopep8)

    If you want it, pylint is also available.
    - [Pylint](https://marketplace.visualstudio.com/items?itemName=ms-python.pylint)

4. **Configure PDM in VS Code**:  
    - Open the integrated terminal in VS Code (`Ctrl+`` or `Cmd+`` on macOS).
    - Ensure that PDM is installed and working by running:
      ```sh
      pdm --version
      ```
    - Use the terminal to run PDM commands as needed, such as `pdm install -G :all`.

5. **Set Up For Debugging**:

To effectively debug and run the project, you will need to configure both `launch.json` (for direct debugging) and `tasks.json` (for task-based workflows). Each serves a specific purpose:

- **`launch.json`**: Use this for direct debugging of specific scripts or modules.
- **`tasks.json`**: Use this to define reusable tasks for running applications, tests, or linters without tying up the debugger (e.g., for distributed Ray connections).

---

    1. Configure Environment Variables
      - **Create a `.env` File For launch.json**
        Create a `.env` file in the root of your project and add the required variables:
        ```env
        ENV_VERSION=YourVersion
        AZURE_TENANT_ID=YourTenantID
        AZURE_CLIENT_ID=YourClientID
        AZURE_CLIENT_SECRET=YourClientSecret
        AZ_APP_CONFIG_URL=YourAppConfigURL
        APP_CONFIG_LABEL=YourLabel
        LOG_LEVEL=INFO
        ENVIRONMENT=dev
        SCHEDULE_TASKS=True
        PYTHONPATH=${workspaceFolder}/Backend
        RAY_DISABLE_MEMORY_MONITOR=1
        RAY_DEBUG=1
        RAY_DEBUG_POST_MORTEM=1
        RAY_PYTHON_INSPECT=1
        ```
        - Create a `.vscode/launch.json` file in the root directory if it doesn't already exist.
        - Add a configuration for debugging your application. For example:
        ```json
        {
            "version": "0.2.0",
            "configurations": [
                {
                "name": "Python: Debug RagApp",
                "type": "debugpy",
                "request": "launch",
                "program": "${workspaceFolder}/clara_api_server/packages/clara_ai_rag_app/main.py",
                "justMyCode": true,
                "console": "integratedTerminal",
                "envFile": "${workspaceFolder}/env_files/pilot/.env"
                }
            ]
        }
        ```
      - Create `tasks.json` and `settings.json` Files
        - settings json content: Add the environment variables to your `.vscode/settings.json` file:
        ```json
        {
            "kpmg_auditchat.env_vars": {
                "ENV_VERSION": "YourVersion",
                "AZURE_TENANT_ID": "YourTenantID",
                "AZURE_CLIENT_ID": "YourClientID",
                "AZURE_CLIENT_SECRET": "YourClientSecret",
                "AZ_APP_CONFIG_URL": "YourAppConfigURL",
                "APP_CONFIG_LABEL": "YourLabel",
                "LOG_LEVEL": "INFO",
                "ENVIRONMENT": "dev",
                "SCHEDULE_TASKS": "True",
                "PYTHONPATH": "${workspaceFolder}/Backend",
                "RAY_DISABLE_MEMORY_MONITOR": "1",
                "RAY_DEBUG": "1",
                "RAY_DEBUG_POST_MORTEM": "1",
                "RAY_PYTHON_INSPECT": "1"
            }
        }
        ```
        - Tasks json content: Define tasks to run your application, linting, or tests. Create a `.vscode/tasks.json` file in your project and add tasks similar to the following:
        ```json
        {
            "version": "2.0.0",
            "tasks": [
                {
                    "label": "Run RagApp",
                    "type": "shell",
                    "command": "python",
                    "args": ["-m", "rag_app.main"],
                    "options": {
                        "env": {
                            "ENV_VERSION": "${config:kpmg_auditchat.env_vars.ENV_VERSION}",
                            "AZURE_TENANT_ID": "${config:kpmg_auditchat.env_vars.AZURE_TENANT_ID}",
                            "AZURE_CLIENT_ID": "${config:kpmg_auditchat.env_vars.AZURE_CLIENT_ID}",
                            "AZURE_CLIENT_SECRET": "${config:kpmg_auditchat.env_vars.AZURE_CLIENT_SECRET}",
                            "AZ_APP_CONFIG_URL": "${config:kpmg_auditchat.env_vars.AZ_APP_CONFIG_URL}",
                            "APP_CONFIG_LABEL": "${config:kpmg_auditchat.env_vars.APP_CONFIG_LABEL}",
                            "LOG_LEVEL": "${config:kpmg_auditchat.env_vars.LOG_LEVEL}",
                            "ENVIRONMENT": "${config:kpmg_auditchat.env_vars.ENVIRONMENT}",
                            "SCHEDULE_TASKS": "${config:kpmg_auditchat.env_vars.SCHEDULE_TASKS}",
                            "OAUTH_CONFIG": "${config:kpmg_auditchat.env_vars.OAUTH_CONFIG}",
                            "SERVICE_PORT": "${config:kpmg_auditchat.env_vars.SERVICE_PORT}",
                            "MICROSERVICE_DETAILS": "${config:kpmg_auditchat.env_vars.MICROSERVICE_DETAILS}",
                            "PYTHONPATH": "${config:kpmg_auditchat.env_vars.PYTHONPATH}" 
                        }
                    }
                },
                {
                    "label": "Run Tests",
                    "type": "shell",
                    "command": "python",
                    "args": ["-m", "nox", "-s", "test"],
                    "options": {
                        "env": {
                            "ENV_VERSION": "${config:kpmg_auditchat.env_vars.ENV_VERSION}",
                            "AZURE_TENANT_ID": "${config:kpmg_auditchat.env_vars.AZURE_TENANT_ID}",
                            "AZURE_CLIENT_ID": "${config:kpmg_auditchat.env_vars.AZURE_CLIENT_ID}",
                            "AZURE_CLIENT_SECRET": "${config:kpmg_auditchat.env_vars.AZURE_CLIENT_SECRET}",
                            "AZ_APP_CONFIG_URL": "${config:kpmg_auditchat.env_vars.AZ_APP_CONFIG_URL}",
                            "APP_CONFIG_LABEL": "${config:kpmg_auditchat.env_vars.APP_CONFIG_LABEL}",
                            "LOG_LEVEL": "${config:kpmg_auditchat.env_vars.LOG_LEVEL}",
                            "ENVIRONMENT": "${config:kpmg_auditchat.env_vars.ENVIRONMENT}",
                            "SCHEDULE_TASKS": "${config:kpmg_auditchat.env_vars.SCHEDULE_TASKS}",
                            "OAUTH_CONFIG": "${config:kpmg_auditchat.env_vars.OAUTH_CONFIG}",
                            "SERVICE_PORT": "${config:kpmg_auditchat.env_vars.SERVICE_PORT}",
                            "MICROSERVICE_DETAILS": "${config:kpmg_auditchat.env_vars.MICROSERVICE_DETAILS}",
                            "PYTHONPATH": "${config:kpmg_auditchat.env_vars.PYTHONPATH}" 
                        },
                        "cwd": "${workspaceFolder}/clara_api_server",
                    }
                }
            ]
        }
        ```

By following these steps, you can seamlessly integrate your development environment with VS Code.

### 3. Install or Update PDM
Ensure you have the latest version of **PDM** installed:
```sh
pip install -U pdm
```

### 4. Navigate to the `clara-api-server` Directory
Change your working directory to the `clara-api-server` directory:
```sh
cd clara-api-server
```

### 5. Install Dependencies
Run the following command to install all dependencies for the project:
```sh
pdm install -G :all
```

---

### Important Notes for Developers

1. **Removing Dependencies**:  
   When removing dependencies, always append the `--no-sync` flag to the command. This ensures that PDM does not sync the environment to the requirements of only one sub-package in this multi-project repository. For example:
   ```sh
   pdm remove <dependency> --no-sync
   ```

2. **Helper Commands**:  
   Check the `pyproject.toml` file for any helper commands defined for workflows. These scripts are designed to simplify common tasks.

3. **Git Ignore Rules**:  
   Do **not** add the following files to any `.gitignore` files:
   - `pyproject.toml`
   - `pdm.toml`
   - `pdm.lock`

   **Do** add `.pdm-python` to git ignore. **Do not** add this file to git tracking.

4. **Shared SDK Packages**:  
   If you make changes to a higher-level project or a shared SDK package, ensure that your changes do not cause unexpected breakage for other users or sub-projects when avoidance is possible.

5. **When Merging**:
   Try to avoid mixing pdm.lock with both **ours** and **theirs** content. If you cannot avoid it, delete the lock file and generate a new one. There is a script to automate this across all projects in the top project with a helper command defined in the master pyproject.toml.

6. **If you add a dependency**:
   - pdm add <package> in the directory of each sub-project that directly requires this package.
   - Update the lockfile of this project and any project that depends on it -
     - chain this logic through the local dependency tree, or just recreate all of them using the helper script.

---

By following these steps and guidelines, you can ensure a smooth development experience while maintaining the integrity of the repository.