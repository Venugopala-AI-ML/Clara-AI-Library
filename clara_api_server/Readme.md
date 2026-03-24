# Project Structure and Tooling Guide

## Overview
Welcome to the **Clara-AI-Library** repository! This repository is designed to support multiple sub-projects, each with its own **pyproject.toml**, while maintaining a unified structure for seamless integration and deployment. 

This guide outlines the steps required for developers to add their own tools to the repository, configure dependencies, and integrate with the **Ray Serve** cluster if needed.

---

## Repository Structure
Below is a general directory structure for the repository:

```
clara_api_server/
│-- packages/
│   │-- my_tool/
│   │   │-- pyproject.toml
│   │   │-- my_tool/
│   │   │   │-- __init__.py
│   │   │   │-- <your_modules>
│-- pyproject.toml  # Root PDM project file
│-- <top level modules>   # Any code used by the top level project
```

Each tool should reside within the `packages` directory as its own independent sub-project.

---

## Existing Packages
- SDK Packages
  - [Api Utilities SDK](packages/clara_ai_sdk_api_utils/)
  - [Azure SDK](packages/clara_ai_sdk_azure/)
  - [Data Models SDK](packages/clara_ai_sdk_datamodels/)
  - [OpenAI SDK](packages/clara_ai_sdk_openai/)
  - [Security SDK](packages/clara_ai_sdk_security/)
- Api/Application Packages
  - [RagApp](packages/clara_ai_rag_app/)
  - [Document Analyzer](packages/clara_ai_doc_analyzer_app/)

---

## Adding a New Sub-Project

Each tool or sub-project should be structured as an independent Python project within the repository. Follow these steps to create and integrate your sub-project:

### 1. Create Your Own `pyproject.toml`
Each sub-project should define its own dependencies using **PDM**. Inside your sub-project directory (e.g., `clara_api_server/packages/my_tool`), create a `pyproject.toml` file with the following structure. Remember to use dashes in the name rather than underscores so you do not end up with mismatches due to PEP-directed replacements of _ characters.:

```toml
[project]
name = "my-tool"
version = "0.1.0"
description = "My custom tool for the project"
authors = ["<Dev Team Name> <noreply@kpmg.com>"]
dependencies = [
    "fastapi>=0.110.0",
    "ray[default,serve]>=2.10.0"
]

[build-system]
requires = ["pdm-backend"]
build-backend = "pdm.backend"
```

### 2. Configure Your Sub-Project's Import Paths
Inside your `pyproject.toml`, use **PDM's `tool.pdm.includes`** to specify the correct import paths based on your project structure. These paths will be at the ROOT level. Top level imports start there.:

```toml
[tool.pdm]
includes = ["my_tool"]
```

Ensure that imports work correctly based on how you structure your code:
```python
from my_tool.<your_modules> import MyToolDeployment
```

### 3. Add Your Sub-Project to the Master `pyproject.toml`
After defining your sub-project, register it in the **root-level `pyproject.toml`** to ensure it's recognized as part of the overall project. Navigate to the root directory and update the dependencies:
```sh
pdm add -e ./packages/my_tool --dev
```
This should add an entry to the top level pyproject.toml that looks like this:
```toml
[tool.pdm.dependencies]
    "-e file:///${PROJECT_ROOT}/packages/my_tool#egg=my-tool",
```

Run the following command within the top level mono-repo project directory to update the environment:
```sh
pdm install -G dev
```

---

## Interfacing with the Ray Serve Cluster

If your tool wishes to deploy within the **Ray Serve** system, follow these guidelines to integrate with the existing cluster.

### 1. Define a Ray Serve Deployment Class
In your sub-project, define a **Ray Serve deployment**:

```python
from ray import serve
from fastapi import FastAPI

app = FastAPI()

@serve.deployment  # prior versions allowed you to set route_prefix="/my-tool" here, but this is deprecated now. 
@serve.ingress(app)
class MyToolDeployment:
    @app.get("/hello")
    def hello(self):
        return {"message": "Hello from MyTool!"}

my_tool = MyToolDeployment.bind()
```

For now, we are going with the approach of making the Controller class a deployment and the Service class a ray Actor, both with asynchronous methods. This should enable the most effective usage of the ray cluster to divide the work for reach request. You shouldn't need to use `@ray.serve.deployment` or `@ray.remote` decorators for any other function or class unless there is a performance reason, such as a need for some sub-task to be parallelized for efficiency.

### 2. Launch Your Tool Alongside Existing Services
The existing **Ray Serve deployment script** (`clara_api_server/main.py`) will scan all of the directories in `sys.path` for the presence of a package containing a sub-package named `clara_api_deployments`. It then looks through each found `clara_api_deployments` for any sub-package containing a module named `app`. The resulting pattern is `clara_api_deployments.package.app`. All such auto-discovered instances of `Tuple[ray.serve.Application, str]` will be included and provided to Ray's `ray.serve.run` function with the associated application name (determined by the name of the variable) and prefix path (the string part of the tuple).

You may also wish to launch your app by itself. You can achieve that with a script like the following. You may wish to use multiple deployments, and if so you might need to make the logic a little bit more complex:

```python
from ray import serve
from my_module.app import my_app

ray.init(
    # configuration parameters
)
serve.start(
    # port and host params
)
serve.run(my_app)
```

### 3. Start Ray Serve with Your Tool
Run the following command from the root directory:
```sh
python -m clara_api_server.main
```
Check the ray dashboard (visible on a url like http://127.0.0.1:8265/). Your app should be listed under deployments. This ensures that your tool is registered and accessible within the ray cluster.

---
### 4. Shutdown Behavior

Proper shutdown handling is critical for ensuring that resources are released and the system exits gracefully, especially in distributed environments like Ray Serve. The SDK provides robust mechanisms to handle both asynchronous and threading-based shutdown signals effectively.

#### Key Components
1. **`async_stop_event`**: An asyncio event used to signal shutdown in asynchronous contexts.
2. **`thread_stop_event`**: A threading event used to signal shutdown for threads.
3. **`shutdown_ray`**: A function that ensures Ray Serve and Ray are properly shut down, cleaning up resources.

#### Shutdown Workflow
During shutdown, the following steps should be performed:
1. Signal the `async_stop_event` and `thread_stop_event` to notify all processes and threads to stop.
2. Use the `shutdown_ray` function to gracefully shut down Ray Serve and the Ray cluster.

#### Example Usage
The following example demonstrates how to integrate the shutdown mechanism into your application:

```python
import asyncio
from clara_ai.api_utils.cli_utils.shutdown_handlers import async_stop_event, shutdown_ray

# Wait for shutdown signal
try:
  print("Application is running. Press Ctrl+C to shut down.")
  asyncio.run(async_stop_event.wait())
finally:
  # Perform cleanup and shut down Ray
  print("Shutting down...")
  shutdown_ray()
```

#### Integration with `ray_main`
The `ray_main` function in the SDK is the central entry point for initializing and running Ray Serve applications. It not only handles the deployment of applications but also integrates the shutdown mechanism seamlessly. Here's how it works:

1. **Initialization**:  
   The `ray_main` function initializes the Ray Serve system and deploys all discovered applications. It ensures that all deployments are properly registered and running.

2. **Waiting for Shutdown Signals**:  
   After deployment, `ray_main` enters a waiting state using `asyncio.run(wait_for_shutdown())`. This ensures that the system remains active and responsive until a shutdown signal is received.

3. **Graceful Shutdown**:  
   When a shutdown signal is detected, `ray_main` ensures a clean exit by:
   - Stopping all threads and processes.
   - Calling the `shutdown_ray` function to release resources and shut down the Ray Serve system.

#### Example `ray_main` Implementation
Below is an example of how `ray_main` integrates the shutdown mechanism:

```python
import asyncio
import ray
import ray.serve
from clara_ai.api_utils.cli_utils.shutdown_handlers import wait_for_shutdown, shutdown_ray

def ray_main():
  try:
    # Initialize Ray and Ray Serve
    ray.init()
    ray.serve.start()

    # Deploy applications (auto-discovery or manual deployment)
    # Example: ray.serve.run(my_app)

    print("Ray Serve is running. Press Ctrl+C to shut down.")
    asyncio.run(wait_for_shutdown())
  finally:
    # Ensure a clean shutdown
    print("Shutting down Ray Serve...")
    shutdown_ray()
```

By using `ray_main` as the central orchestrator, developers can ensure that their applications are deployed, monitored, and shut down in a structured and reliable manner. This design not only simplifies the management of distributed systems but also minimizes the risk of resource leaks or abrupt terminations.

---

## Logging Features

### Overview

The logging system in this project is designed to handle distributed logging in a Ray-based environment. It consists of three main components:

1. **LogAggregator**: A Ray actor that collects log records in a thread-safe queue.
2. **RayLogHandler**: A custom logging handler that sends log records to the `LogAggregator`.
3. **LogConsumer**: A consumer that retrieves log records from the `LogAggregator` and forwards them to the local logging system.

This setup ensures that logs generated by distributed workers are centralized and can be processed or stored efficiently.

---

### Components

#### LogAggregator
The `LogAggregator` is a Ray actor that maintains a thread-safe `deque` for storing log records. It provides methods to:
- **`add_log(log_record)`**: Add a log record to the queue.
- **`get_logs(num_logs=1)`**: Retrieve up to `num_logs` log records from the queue.
- **`count_logs()`**: Get the number of log records currently in the queue.

> **Note**: Ensure that the `LogAggregator` actor is running before attempting to send or retrieve logs.

#### RayLogHandler
The `RayLogHandler` is a custom logging handler that sends log records to the `LogAggregator`. It integrates seamlessly with Python's logging framework and provides the following features:
- **Automatic Reconnection**: The `log_aggregator` property ensures the handler reconnects to the `LogAggregator` if it becomes unavailable.
- **Error Handling**: The `emit` method gracefully handles errors using the `handleError` method, ensuring that logging does not disrupt the application.

> **Usage**: Attach the `RayLogHandler` to your logger to send logs to the `LogAggregator`.

#### LogConsumer
The `LogConsumer` retrieves logs from the `LogAggregator` and forwards them to the local logging system. This allows centralized processing of logs in the driver.

#### LogConsumerThread and Associated Instance Module
The `LogConsumerThread` is a threading-based implementation that continuously consumes logs from the `LogAggregator` in the background and forwards them to the local logging system. It ensures that logs are processed in real-time and supports thread-safe operations. It ensures asynchronous log processing without blocking the main application. The thread can be started and stopped using its `start()` and `stop()` methods, providing flexibility and control over its lifecycle.

- **`start()`**: Starts the log consumer thread.
- **`stop()`**: Stops the thread and ensures all pending logs are processed.

> **Best Practice**: Start the `LogConsumerThread` early in your application and stop it gracefully during shutdown.

The associated instance module (`log_consumer_thread_instance.py`) acts as a manager for the `LogConsumerThread`. It provides functions to safely start (`start_log_consumer_thread()`) and stop (`stop_log_consumer_thread()`) the thread, ensuring proper resource management and preventing multiple instances from running simultaneously.

This design facilitates efficient log handling in distributed environments, enabling centralized logging while maintaining application performance and reliability.

---

### Usage

#### Setting Up the LogAggregator
```python
import ray
from clara_ai.api_utils.log_aggregator import LogAggregator

# Start Ray
ray.init()

# Create a LogAggregator actor
log_aggregator = LogAggregator.remote()
```

#### Configuring the RayLogHandler
```python
import logging
from clara_ai.api_utils.log_aggregator import RayLogHandler

# Create a logger
logger = logging.getLogger("example_logger")
logger.setLevel(logging.INFO)

# Add the RayLogHandler
ray_handler = RayLogHandler(log_aggregator)
logger.addHandler(ray_handler)

# Log a message
logger.info("This is a log message from a worker.")
```

#### Consuming Logs in the Driver
```python
from clara_ai.api_utils.log_aggregator import LogConsumer

# Create a local logger
local_logger = logging.getLogger("local_logger")
local_logger.setLevel(logging.INFO)

# Create a LogConsumer
log_consumer = LogConsumer(log_aggregator, local_logger)

# Consume logs
log_consumer.consume_logs()
```

---

### Example Logging Workflow

1. Start the `LogAggregator` actor in the driver.
2. Configure workers to use the `RayLogHandler` to send logs to the `LogAggregator`.
3. Use the `LogConsumer` in the driver to retrieve and process logs.

This setup ensures that logs from distributed workers are centralized and can be processed or stored efficiently.

---

### Logging Notes

- Ensure that Ray is properly initialized before using the logging components.
- The `LogConsumer` should be run in the driver to process logs from the `LogAggregator`.

---
## Versioning and Automated Bump Process

We use **bumpversion** to manage versioning for each sub-project within the mono-repo. Since each sub-project has independent versioning, we **do not use version tags (`tag = false`)**—global tags aren’t meaningful when every package maintains its own version.

### 1. Conventional Commit Format

Commit messages must follow this pattern:

```
<type>(<scope>): <description>
```

Where:
- **`<type>`** describes the nature of the change.
- **`<scope>`** (optional) specifies the affected sub-project.
- **`<description>`** is a brief explanation of the change.

Our recognized commit types in the script are:
- **`feat`**  
- **`fix`**  
- **`perf`**  
- **`build`**  
- **`revert`**  
- **`pre`** (for pre-release bumps)

Other commit types per the conventional commit format are allowed, but they do not signal a bumpversion requirement.

Additionally, we use two modifiers in the commit message's symbol segment:
- **`!`**: Always forces a major bump.
- **`+`**: Indicates that the perf bump should be one level higher than the default—e.g., from patch to minor.  
  > **Note:** In the current script, only `perf` commits check for `+`. 

#### 2. Version Bump Table

| Commit Type | Default Bump (No Modifier) | With `+` Modifier (Intended)          | With `!` Modifier (Explicit)    |
|-------------|----------------------------|---------------------------------------|---------------------------------|
| **feat**    | minor                      | patch                                 | major                           |
| **fix**     | patch                      | patch                                 | major                           |
| **build**   | patch                      | patch                                 | major                           |
| **revert**  | patch                      | patch                                 | major                           |
| **perf**    | patch                      | **minor** (bump higher than patch)    | major                           |
| **pre**     | pre-release                | pre-release                           | pre-release                     |

*Current behavior in the script:*  
- For commit type `pre`, the bump is set to pre-release.  
- For any commit where the symbol contains `!`, a major bump is triggered.  
- For `perf` commits, if the symbol contains `+`, it bumps to minor; otherwise, it defaults to patch.  
- For other types (`feat`, `fix`, `build`, `revert`), the script currently does not consider the `+` modifier and simply uses their default bumps (minor for `feat` and patch for the rest).

### 3. Automated Version Bumping

A **GitHub Actions** workflow is in place that runs on pushes to the `main` and `dev` branches. The workflow performs the following steps:

1. **Detection:**  
   It scans the commit history to detect which sub-projects (located in the `packages` directory or the root project) have changes.

2. **Analysis:**  
   It reads the commit messages and determines the appropriate version bump for each affected sub-project using the logic above.

3. **Version Update:**  
   For each sub-project, it updates the version in the `pyproject.toml` file via **bumpversion**. (Remember, each sub-project includes its own `.bumpversion.cfg` with `tag = false`.)

4. **Commit & Push:**  
   The workflow commits the version changes and pushes them back to the repository, ensuring that versioning stays in sync with the changes made.

This automated process minimizes manual intervention while ensuring that every change that adheres to the conventional commit format triggers the appropriate version bump.

### 4. Running Bumpversion Manually

If you ever need to trigger a version bump manually, you can run:

```sh
python -m workflow_helpers.bump_version_helper bump
```

Or specify a particular level (if necessary):

```sh
bumpversion patch  # Default bump for fixes without modifiers
bumpversion minor  # For a minor bump
bumpversion major  # For a major bump
```

---

## Best Practices
- Follow **modular development**—each sub-project should be independent but able to integrate seamlessly.
- Use **PDM** for dependency management.
- Keep API routes **organized** and avoid conflicting prefixes and module import paths when using Ray Serve.
- Maintain **documentation** within your sub-project for future maintainers.
- Please use proper **docstrings**. This means each module file should have one prior to the imports, one at the beginning of each class, and within each function. If possible describe the purpose of directory modules in a docstring placed within each `__init__.py` file.
- It is of utmost importance that you familiarize yourself with the `ray.remote` decorator and its implications when used on **functions** (creates a remote callable function) and **classes** (creates a ray Actor) and how these integrate with async loops and methods.

For any questions, feel free to reach out to the rag_app maintainers or refer to the project's internal documentation.

---

# Setting Up VS Code for Ray Distributed Debugging

The Ray Distributed Debugger extension in VS Code enables you to pause and inspect remote Ray tasks as if you were debugging a local application. Follow these steps to configure your development environment:

## Prerequisites

- **Ray Version:** Ensure you’re using Ray v2.9.1 or above.
- **VS Code:** Have Visual Studio Code installed.
- **VS Code Extension:** Install the [Ray Distributed Debugger](citeturn0fetch1) extension.
- **Python Dependencies:** Install required packages:
  ```bash
  pip install "ray[default]" debugpy
  ```

## Configure Ray to Enable Debugging

When initializing your Ray cluster, set the `RAY_DEBUG` environment variable so that workers pause on breakpoints. For post-mortem debugging (i.e., freezing failing tasks), you can also set `RAY_DEBUG_POST_MORTEM`.

```python
import ray

ray.init(runtime_env={
    "env_vars": {
        "RAY_DEBUG": "1",
        # Optional: Enable post-mortem debugging on unhandled exceptions
        "RAY_DEBUG_POST_MORTEM": "1"
    }
})
```

## Update Your VS Code Debug Configuration

You may need to update your **launch.json** or **.env** files to ensure the required environment variables are available when debugging. For example, add the following in your **launch.json**:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug Ray Task",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/job.py",
      "env": {
        "RAY_DEBUG": "1",
        "RAY_DEBUG_POST_MORTEM": "1"
      },
      "console": "integratedTerminal"
    }
  ]
}
```

Alternatively, if you manage environment variables via a **.env** file, add these lines:

```
RAY_DEBUG=1
RAY_DEBUG_POST_MORTEM=1
```

and reference the file in your **launch.json**:

```json
"envFile": "${workspaceFolder}/.env"
```

## Running and Attaching the Debugger

1. **Start Your Ray Cluster:**  
   Run the app. It will start a ray cluster, which should be in debug mode if you have the correct environmental variables set. Running it in a debug process should enable the debugger and link it to the main process.

2. **Trigger Breakpoints:**  
   Insert `breakpoint()` statements in your remote Ray tasks. When the task execution hits the breakpoint, it will pause, and the terminal will display a message similar to:
   ```
   (test pid=3459) Ray debugger is listening on 10.0.0.241:48101
   (test pid=3459) Waiting for debugger to attach...
   ```

3. **Attach the Debugger:**  
   Open the Ray Debugger view in the VS Code sidebar. Paused tasks will be listed there. Click on a paused task to attach the debugger to that remote process, and then use the VS Code debugging tools as you normally would.

By following these steps, your Ray worker processes will respect breakpoints, and you can seamlessly debug distributed tasks with VS Code.


---

## Useful Links
- [Ray Serve Documentation](https://docs.ray.io/en/latest/serve/index.html)
- [Ray Distributed Debugger Documentation](https://docs.ray.io/en/latest/ray-observability/ray-distributed-debugger.html)
- [Ray Distributed Debugger Marketplace Page](https://marketplace.visualstudio.com/items?itemName=anyscalecompute.ray-distributed-debugger)
- [PDM Documentation](https://pdm.fming.dev/latest/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [bumpversion Documentation](https://github.com/peritus/bumpversion)

