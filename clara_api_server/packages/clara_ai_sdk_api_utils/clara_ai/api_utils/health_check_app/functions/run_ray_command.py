import re
import subprocess

from beartype.typing import Dict, List, Optional

from clara_ai.api_utils.logging.app_logging import LoggerType


async def run_ray_command(
        command: str,
        logger: LoggerType,
        extra_args: Optional[List[str]] = None,
    ) -> Dict[str, str]:
    """Run a Ray command and return the output."""
    try:
        full_command = ['ray', command]
        if extra_args:
            full_command += list(extra_args)
        logger.info(f"Running command: \"{' '.join(full_command)}\"")
        result = subprocess.run(full_command, shell=True, capture_output=True)
        if result.returncode != 0:
            logger.error(f"Command failed with error: {result.stderr.decode()}")
            return []
        newline_multi_pattern = re.compile("(?:\r?\n)+")
        output_lines = newline_multi_pattern.sub("\n", result.stdout.decode())
        error_lines = newline_multi_pattern.sub("\n", result.stderr.decode())

        logger.debug(
            f"Command StdOut: {output_lines}\n"
            f"Command StdError: {error_lines}"
        )
        return {
            'std_out': output_lines, 
            'std_err': error_lines,
        }
    except Exception as e:
        logger.exception("Failed to run command:", exc_info=e)
        return None, None