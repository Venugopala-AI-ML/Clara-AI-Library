import logging

# Configure the logger
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)

# Create a logger instance
logger = logging.getLogger("Agent Logger")


class RequestIDFilter(logging.Filter):
    def __init__(self, rest_id):
        super().__init__()
        self.rest_id = rest_id

    def filter(self, record):
        record.rest_id = self.rest_id
        return True


def create_logger(rest_id):
    """
    Creates and configures a custom logger with a specified request ID.
    Args:
        rest_id (str): The unique identifier for the request to be included in log messages.
    Returns:
        logging.Logger: A configured logger instance with a console handler and a custom filter.
    """
    logger = logging.getLogger("Agents")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        # Create console handler and set level to debug
        ch = logging.StreamHandler()
        ch.setLevel(logging.DEBUG)

        # Create formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - [%(rest_id)s] - %(message)s"
        )

        # Add formatter to ch
        ch.setFormatter(formatter)

        # Add ch to logger
        logger.addHandler(ch)

    # Add the custom filter to logger
    logger.addFilter(RequestIDFilter(rest_id))

    return logger
