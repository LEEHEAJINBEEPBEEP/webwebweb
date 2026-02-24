"""
Image classification and resize service for WORKS uploader.
Classifies images by filename prefix and resizes them for upload.
"""

import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from typing import List, Optional
from PIL import Image

from image_processor import ImageProcessor
import config


@dataclass
class PreparedImages:
    """Holds paths to resized images ready for upload."""
    list_image: Optional[str] = None
    list_image_is_landscape: bool = True
    detail_image: Optional[str] = None
    content_images: List[str] = field(default_factory=list)
    # Editor images: 리스트이미지 first, then 내용이미지 (all 1024px)
    editor_images: List[str] = field(default_factory=list)
    temp_dir: Optional[str] = None

    def cleanup(self):
        """Remove temporary directory and all resized files."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)


class UploaderImageService:
    """Classifies and resizes images from a project folder for WORKS upload."""

    # Supported image extensions
    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff"}

    @staticmethod
    def prepare_images(folder_path: str) -> PreparedImages:
        """
        Scan folder, classify images by prefix, resize, and return prepared paths.

        Args:
            folder_path: Path to project folder containing images

        Returns:
            PreparedImages with resized file paths in a temp directory
        """
        temp_dir = tempfile.mkdtemp(prefix="works_upload_")
        result = PreparedImages(temp_dir=temp_dir)

        files = UploaderImageService._list_image_files(folder_path)

        # Collect originals for editor image preparation
        list_image_originals = []
        content_image_originals = []

        for file_path in files:
            filename = os.path.basename(file_path)
            name_no_ext = os.path.splitext(filename)[0]

            if name_no_ext.startswith(config.PREFIX_LIST_IMAGE):
                result.list_image = UploaderImageService._resize_list_image(
                    file_path, temp_dir
                )
                result.list_image_is_landscape = UploaderImageService._is_landscape(
                    file_path
                )
                list_image_originals.append(file_path)

            elif name_no_ext.startswith(config.PREFIX_DETAIL_IMAGE):
                result.detail_image = UploaderImageService._resize_detail_image(
                    file_path, temp_dir
                )

            elif name_no_ext.startswith(config.PREFIX_CONTENT_IMAGE):
                resized = UploaderImageService._resize_content_image(
                    file_path, temp_dir
                )
                result.content_images.append(resized)
                content_image_originals.append(file_path)

        # Sort content images by filename number
        result.content_images.sort(key=UploaderImageService._extract_number)

        UploaderImageService._build_editor_images(
            result=result,
            temp_dir=temp_dir,
            list_image_originals=list_image_originals,
            content_image_originals=content_image_originals,
        )

        return result

    @staticmethod
    def prepare_images_from_manual(
        list_image: Optional[str],
        detail_image: Optional[str],
        content_images: List[str],
    ) -> PreparedImages:
        """
        Prepare images from manually selected file paths (drag-and-drop UI mode).
        """
        temp_dir = tempfile.mkdtemp(prefix="works_upload_")
        result = PreparedImages(temp_dir=temp_dir)

        list_image_originals: List[str] = []
        content_image_originals: List[str] = []

        if list_image:
            result.list_image = UploaderImageService._resize_list_image(list_image, temp_dir)
            result.list_image_is_landscape = UploaderImageService._is_landscape(list_image)
            list_image_originals.append(list_image)

        if detail_image:
            result.detail_image = UploaderImageService._resize_detail_image(detail_image, temp_dir)

        for img in content_images or []:
            resized = UploaderImageService._resize_content_image(img, temp_dir)
            result.content_images.append(resized)
            content_image_originals.append(img)

        result.content_images.sort(key=UploaderImageService._extract_number)
        UploaderImageService._build_editor_images(
            result=result,
            temp_dir=temp_dir,
            list_image_originals=list_image_originals,
            content_image_originals=content_image_originals,
        )
        return result

    @staticmethod
    def prepare_news_images_from_manual(
        list_image: Optional[str],
        content_images: List[str],
    ) -> PreparedImages:
        """
        Prepare images for NEWS drag-and-drop mode.

        NEWS list image is resized to fixed width 400px while preserving aspect ratio.
        """
        temp_dir = tempfile.mkdtemp(prefix="news_upload_")
        result = PreparedImages(temp_dir=temp_dir)

        if list_image:
            result.list_image = UploaderImageService._resize_news_list_image(list_image, temp_dir)

        for img in content_images or []:
            resized = UploaderImageService._resize_content_image(img, temp_dir)
            result.content_images.append(resized)

        result.content_images.sort(key=UploaderImageService._extract_number)
        return result

    @staticmethod
    def scan_images(folder_path: str) -> dict:
        """
        Scan folder and return classification without resizing.
        Useful for preview in GUI.

        Returns:
            dict with keys: list_image, detail_image, content_images (original paths)
        """
        files = UploaderImageService._list_image_files(folder_path)
        classified = {
            "list_image": None,
            "detail_image": None,
            "content_images": [],
            "editor_images": [],  # 리스트이미지 + 내용이미지 (에디터 삽입용)
        }
        list_imgs = []
        content_imgs = []

        for file_path in files:
            filename = os.path.basename(file_path)
            name_no_ext = os.path.splitext(filename)[0]

            if name_no_ext.startswith(config.PREFIX_LIST_IMAGE):
                classified["list_image"] = file_path
                list_imgs.append(file_path)
            elif name_no_ext.startswith(config.PREFIX_DETAIL_IMAGE):
                classified["detail_image"] = file_path
            elif name_no_ext.startswith(config.PREFIX_CONTENT_IMAGE):
                classified["content_images"].append(file_path)
                content_imgs.append(file_path)

        classified["content_images"].sort(
            key=UploaderImageService._extract_number
        )
        # Editor images: 리스트이미지 first, then 내용이미지
        list_imgs.sort(key=UploaderImageService._extract_number)
        content_imgs.sort(key=UploaderImageService._extract_number)
        classified["editor_images"] = list_imgs + content_imgs

        return classified

    @staticmethod
    def _list_image_files(folder_path: str) -> List[str]:
        """List all image files in folder."""
        result = []
        for f in os.listdir(folder_path):
            ext = os.path.splitext(f)[1].lower()
            if ext in UploaderImageService.IMAGE_EXTENSIONS:
                result.append(os.path.join(folder_path, f))
        return result

    @staticmethod
    def _is_landscape(image_path: str) -> bool:
        """Check if image is landscape (width > height)."""
        with Image.open(image_path) as img:
            return img.width > img.height

    @staticmethod
    def _resize_to_width(image_path: str, target_width: int, output_path: str) -> str:
        """Resize image to target width maintaining aspect ratio."""
        processor = ImageProcessor(image_path)
        try:
            target_height = processor.calculate_height_from_width(target_width)
            processor.save_resized_image(
                target_width, target_height, output_path,
                jpeg_quality=config.DEFAULT_JPEG_QUALITY
            )
        finally:
            processor.close()
        return output_path

    @staticmethod
    def _resize_list_image(image_path: str, temp_dir: str) -> str:
        """Resize list image based on orientation."""
        is_landscape = UploaderImageService._is_landscape(image_path)
        target_width = (
            config.LIST_IMAGE_WIDTH_LANDSCAPE
            if is_landscape
            else config.LIST_IMAGE_WIDTH_PORTRAIT
        )
        output = os.path.join(temp_dir, "list_image.jpg")
        return UploaderImageService._resize_to_width(image_path, target_width, output)

    @staticmethod
    def _resize_news_list_image(image_path: str, temp_dir: str) -> str:
        """Resize NEWS list image to 400px width (keep aspect ratio)."""
        output = os.path.join(temp_dir, "news_list_image.jpg")
        return UploaderImageService._resize_to_width(image_path, config.NEWS_LIST_IMAGE_WIDTH, output)

    @staticmethod
    def _resize_detail_image(image_path: str, temp_dir: str) -> str:
        """Resize detail image to 1800px width."""
        output = os.path.join(temp_dir, "detail_image.jpg")
        return UploaderImageService._resize_to_width(
            image_path, config.DETAIL_IMAGE_WIDTH, output
        )

    @staticmethod
    def _resize_content_image(image_path: str, temp_dir: str) -> str:
        """Resize content image to 1024px width."""
        basename = os.path.basename(image_path)
        output = os.path.join(temp_dir, f"content_{basename}")
        # Ensure jpg extension
        if not output.lower().endswith((".jpg", ".jpeg")):
            output = os.path.splitext(output)[0] + ".jpg"
        return UploaderImageService._resize_to_width(
            image_path, config.CONTENT_IMAGE_WIDTH, output
        )

    @staticmethod
    def _build_editor_images(
        result: PreparedImages,
        temp_dir: str,
        list_image_originals: List[str],
        content_image_originals: List[str],
    ) -> None:
        """Build editor image list: list image first, then content images (all 1024px)."""
        list_image_originals.sort(key=UploaderImageService._extract_number)
        content_image_originals.sort(key=UploaderImageService._extract_number)

        for file_path in list_image_originals:
            basename = os.path.basename(file_path)
            output = os.path.join(temp_dir, f"editor_list_{basename}")
            if not output.lower().endswith((".jpg", ".jpeg")):
                output = os.path.splitext(output)[0] + ".jpg"
            UploaderImageService._resize_to_width(file_path, config.CONTENT_IMAGE_WIDTH, output)
            result.editor_images.append(output)

        for file_path in content_image_originals:
            basename = os.path.basename(file_path)
            output = os.path.join(temp_dir, f"editor_content_{basename}")
            if not output.lower().endswith((".jpg", ".jpeg")):
                output = os.path.splitext(output)[0] + ".jpg"
            UploaderImageService._resize_to_width(file_path, config.CONTENT_IMAGE_WIDTH, output)
            result.editor_images.append(output)

    @staticmethod
    def _extract_number(file_path: str) -> int:
        """Extract number from filename for sorting (e.g., '내용이미지01.jpg' → 1)."""
        basename = os.path.basename(file_path)
        name = os.path.splitext(basename)[0]
        numbers = re.findall(r"\d+", name)
        return int(numbers[-1]) if numbers else 0
