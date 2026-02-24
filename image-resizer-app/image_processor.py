"""
Domain layer: Image processing business logic.
Pure business logic with no external dependencies on GUI or frameworks.
"""

from PIL import Image
from typing import Tuple, Optional
import os


class ImageProcessingError(Exception):
    """Domain-specific exception for image processing errors."""
    pass


class ImageProcessor:
    """
    Handles image processing operations with aspect ratio preservation.
    Domain service that encapsulates image manipulation business rules.
    """

    def __init__(self, image_path: str):
        """
        Initialize the processor with an image file.

        Args:
            image_path: Path to the image file

        Raises:
            ImageProcessingError: If image cannot be loaded
        """
        try:
            self.image_path = image_path
            self.image = Image.open(image_path)
            self.original_width, self.original_height = self.image.size
            self.file_size_bytes = os.path.getsize(image_path)
        except Exception as e:
            raise ImageProcessingError(f"이미지를 불러올 수 없습니다: {str(e)}")

    @property
    def filename(self) -> str:
        """Get the filename without path."""
        return os.path.basename(self.image_path)

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size_bytes / (1024 * 1024)

    @property
    def aspect_ratio(self) -> float:
        """Calculate the aspect ratio (width/height)."""
        return self.original_width / self.original_height

    def calculate_height_from_width(self, width: int) -> int:
        """
        Calculate height maintaining aspect ratio given width.

        Args:
            width: Desired width in pixels

        Returns:
            Calculated height in pixels (rounded to integer)
        """
        height = width / self.aspect_ratio
        return round(height)

    def calculate_width_from_height(self, height: int) -> int:
        """
        Calculate width maintaining aspect ratio given height.

        Args:
            height: Desired height in pixels

        Returns:
            Calculated width in pixels (rounded to integer)
        """
        width = height * self.aspect_ratio
        return round(width)

    def calculate_dimensions_from_percentage(self, percentage: float) -> Tuple[int, int]:
        """
        Calculate new dimensions based on percentage of original size.

        Args:
            percentage: Scale percentage (e.g., 50 for 50%, 200 for 200%)

        Returns:
            Tuple of (width, height) in pixels
        """
        scale_factor = percentage / 100.0
        new_width = round(self.original_width * scale_factor)
        new_height = round(self.original_height * scale_factor)
        return new_width, new_height

    def calculate_percentage(self, width: int, height: int) -> float:
        """
        Calculate the percentage scale based on new dimensions.
        Uses width as reference for percentage calculation.

        Args:
            width: New width in pixels
            height: New height in pixels

        Returns:
            Percentage relative to original size
        """
        percentage = (width / self.original_width) * 100
        return round(percentage, 2)

    def resize_image(self, width: int, height: int) -> Image.Image:
        """
        Resize the image to specified dimensions using Lanczos resampling.

        Args:
            width: Target width in pixels
            height: Target height in pixels

        Returns:
            Resized PIL Image object

        Raises:
            ImageProcessingError: If resizing fails
        """
        try:
            if width <= 0 or height <= 0:
                raise ImageProcessingError("너비와 높이는 0보다 커야 합니다.")

            resized_image = self.image.resize(
                (width, height),
                Image.Resampling.LANCZOS
            )
            return resized_image
        except Exception as e:
            raise ImageProcessingError(f"이미지 크기 조정 실패: {str(e)}")

    def save_resized_image(
        self,
        width: int,
        height: int,
        output_path: str,
        jpeg_quality: int = 95
    ) -> None:
        """
        Resize and save the image to specified path.

        Args:
            width: Target width in pixels
            height: Target height in pixels
            output_path: Path where to save the resized image
            jpeg_quality: JPEG quality (1-100), only used for JPEG format

        Raises:
            ImageProcessingError: If save operation fails
        """
        try:
            resized_image = self.resize_image(width, height)

            # Determine save parameters based on file format
            file_ext = os.path.splitext(output_path)[1].lower()
            save_kwargs = {}

            if file_ext in ['.jpg', '.jpeg']:
                # Convert RGBA to RGB for JPEG
                if resized_image.mode == 'RGBA':
                    rgb_image = Image.new('RGB', resized_image.size, (255, 255, 255))
                    rgb_image.paste(resized_image, mask=resized_image.split()[3])
                    resized_image = rgb_image
                save_kwargs['quality'] = jpeg_quality
                save_kwargs['optimize'] = True
            elif file_ext == '.png':
                save_kwargs['optimize'] = True

            resized_image.save(output_path, **save_kwargs)
        except Exception as e:
            raise ImageProcessingError(f"이미지 저장 실패: {str(e)}")

    def get_preview_image(self, max_width: int, max_height: int) -> Image.Image:
        """
        Get a preview version of the image that fits within the specified dimensions.
        This is for display purposes only and maintains aspect ratio.

        Args:
            max_width: Maximum preview width
            max_height: Maximum preview height

        Returns:
            PIL Image scaled to fit preview area
        """
        # Calculate scaling to fit within preview area
        width_ratio = max_width / self.original_width
        height_ratio = max_height / self.original_height
        scale_ratio = min(width_ratio, height_ratio)

        preview_width = round(self.original_width * scale_ratio)
        preview_height = round(self.original_height * scale_ratio)

        preview_image = self.image.resize(
            (preview_width, preview_height),
            Image.Resampling.LANCZOS
        )
        return preview_image

    def close(self) -> None:
        """Close the image file to free resources."""
        if self.image:
            self.image.close()
