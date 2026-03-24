import io

from beartype import beartype
from beartype.typing import Tuple, Union
from PIL import Image

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


@beartype
def is_icon(
        image_bytes: Union[bytes, io.BytesIO], size_threshold: int = 10240,
        dimension_threshold: Tuple[int, int] = (64, 64)
        ) -> bool:
    """Determine if the image is an icon based on file size and dimensions.

    :param image_bytes: The image file in io.BytesIO format.
    :param size_threshold: File size in bytes to filter as an icon (default 10KB).
    :param dimension_threshold: Maximum dimensions (width, height) for an icon (default 64x64).
    :return: True if the image is likely an icon, False otherwise.
    """
    # Check if it's a BytesIO object or raw bytes
    if isinstance(image_bytes, io.BytesIO):
        # For BytesIO objects, use getbuffer to get size
        file_size = image_bytes.getbuffer().nbytes
    else:
        # For raw bytes, use len
        file_size = len(image_bytes)

    # Check if the file size is below the threshold
    if file_size <= size_threshold:
        return True

    # Check image dimensions
    try:
        # Convert bytes to a BytesIO object for PIL to open, if it's not already a BytesIO
        if not isinstance(image_bytes, io.BytesIO):
            image_bytes = io.BytesIO(image_bytes)

        image = Image.open(image_bytes)
        width, height = image.size

        # Check if the dimensions are below the threshold
        if width <= dimension_threshold[0] and height <= dimension_threshold[1]:
            return True
    except Exception as e:
        logger.error("Error processing image", exc_info=e)

    return False
