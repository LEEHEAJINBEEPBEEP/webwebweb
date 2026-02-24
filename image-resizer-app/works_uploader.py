"""
Selenium automation engine for WORKS board uploader.
Handles browser management, login, navigation, and form filling.
"""

import os
import time
import re
from typing import Callable, Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    JavascriptException,
)
from webdriver_manager.chrome import ChromeDriverManager

from memo_parser import MemoData
from uploader_image_service import PreparedImages
import config


class WorksUploaderError(Exception):
    """Exception raised during WORKS upload automation."""
    pass


class WorksUploader:
    """
    Selenium-based automation for filling the WORKS board registration form.
    Runs Chrome in visible mode so the user can monitor progress.
    """

    def __init__(self, log_callback: Optional[Callable[[str], None]] = None):
        """
        Args:
            log_callback: Optional function to receive progress messages.
        """
        self.driver: Optional[webdriver.Chrome] = None  # type: ignore
        self._log = log_callback or (lambda msg: None)

    # ── Browser lifecycle ──

    def start_browser(self):
        """Launch Chrome with stealth settings to avoid bot detection."""
        self._log("Chrome 브라우저를 시작합니다...")
        options = Options()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)

        # Remove navigator.webdriver flag via CDP
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
        )

        self.driver.implicitly_wait(config.SELENIUM_IMPLICIT_WAIT)
        self.driver.set_page_load_timeout(config.SELENIUM_PAGE_LOAD_TIMEOUT)
        self._log("브라우저가 시작되었습니다.")

    def close_browser(self):
        """Close the browser. Called only when user is done."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    # ── Login ──

    def login(self, user_id: str, password: str):
        """Navigate to admin login page and authenticate."""
        self._ensure_driver()
        self._log("관리자 페이지로 이동합니다...")
        self.driver.get(config.ADMIN_LOGIN_URL)
        time.sleep(1)

        self._log("로그인 중...")
        try:
            # Find and fill login form fields
            id_input = self._wait_for(By.CSS_SELECTOR, "input[name='id'], input[name='user_id'], input[name='mb_id'], input[type='text']")
            id_input.clear()
            id_input.send_keys(user_id)

            pw_input = self._wait_for(By.CSS_SELECTOR, "input[name='pw'], input[name='password'], input[name='mb_password'], input[type='password']")
            pw_input.clear()
            pw_input.send_keys(password)

            # Click login button
            login_btn = self._wait_for(By.CSS_SELECTOR, "button[type='submit'], input[type='submit'], .btn_login, #loginBtn")
            login_btn.click()
            time.sleep(2)

            self._log("로그인 완료.")
        except TimeoutException:
            raise WorksUploaderError("로그인 폼을 찾을 수 없습니다. URL을 확인해주세요.")

    # ── Navigation ──

    def navigate_to_register(self):
        """Navigate directly to WORKS board registration form page."""
        self._ensure_driver()
        self._log("WORKS 게시판 등록 페이지로 이동합니다...")
        self.driver.get(config.WORKS_REGISTER_URL)
        time.sleep(2)
        self._log("등록 페이지에 도착했습니다.")

    def open_news_register_in_new_window(self):
        """Open NEWS register page in a new browser window."""
        self._ensure_driver()
        self._log("NEWS 등록 페이지를 새 창으로 엽니다...")
        self.driver.execute_script("window.open(arguments[0], '_blank');", config.NEWS_REGISTER_URL)
        time.sleep(1)
        self.driver.switch_to.window(self.driver.window_handles[-1])
        time.sleep(1)
        self._log("NEWS 등록 페이지 새 창에 도착했습니다.")

    # ── Form filling ──

    def fill_form(self, memo: MemoData, images: PreparedImages):
        """Fill the WORKS registration form with memo data and images."""
        self._ensure_driver()
        self._log("폼 작성을 시작합니다...")

        # 1. 노출여부 radio → 항상 '미노출' 기본값
        self._select_radio_by_label("미노출")
        self._log("노출여부 설정 완료: 미노출")

        # 2. 카테고리 checkbox (DESIGN / CM)
        #    제목(프로젝트명)에 '건설사업관리' 포함 → CM, 그 외 → DESIGN
        project_title = (memo.제목 or memo.프로젝트명 or "").strip()
        category = "CM" if "건설사업관리" in project_title else "DESIGN"
        self._click_checkbox_by_label(category)
        self._log(f"카테고리 설정 완료: {category}")

        # 3. MARKET - 용도 기반 자동 감지 (중복 선택 가능)
        market_labels = self._detect_market(memo.용도, project_title)
        if market_labels:
            for label in market_labels:
                self._click_checkbox_by_label(label)
            self._log(f"MARKET 설정 완료: {', '.join(market_labels)} (용도: {memo.용도})")
        else:
            self._log(f"MARKET 자동 감지 실패 (용도: {memo.용도})")
        
        # 4. LOCATION - 대지위치 기반 자동 감지
        location_label = self._detect_location(memo.대지위치)
        if location_label:
            self._click_checkbox_by_label(location_label)
            self._log(f"LOCATION 설정 완료: {location_label} (대지위치: {memo.대지위치})")
        else:
            self._log(f"LOCATION 자동 감지 실패 (대지위치: {memo.대지위치})")
        
        # 5. Year - 설계/준공 기반 자동 감지
        year_label = self._detect_year_range(memo.설계준공)
        if year_label:
            self._click_checkbox_by_label(year_label)
            self._log(f"Year 설정 완료: {year_label} (설계/준공: {memo.설계준공})")
        else:
            self._log(f"Year 자동 감지 실패 (설계/준공: {memo.설계준공})")

        # 6. Text fields
        self._fill_text_fields(memo)
        self._log("텍스트 필드 입력 완료")

        # 7. 리스트 이미지 TYPE radio
        type_label = "가로형" if images.list_image_is_landscape else "세로형"
        self._select_radio_by_label(type_label)
        self._log(f"리스트 이미지 TYPE: {type_label}")

        # 8. 리스트 이미지 file upload
        if images.list_image:
            self._upload_file_near_label("리스트 이미지", images.list_image)
            self._log("리스트 이미지 업로드 완료")

        # 9. 상세 이미지 file upload
        if images.detail_image:
            self._upload_file_near_label("상세 이미지", images.detail_image)
            self._log("상세 이미지 업로드 완료")

        # 10. 상부컨텐츠 WYSIWYG editor (리스트이미지 → 내용이미지 순서)
        if memo.설계소묘 or images.editor_images:
            self._fill_editor(memo.설계소묘, images.editor_images)
            self._log("상부컨텐츠 에디터 작성 완료")

        self._log("폼 작성이 완료되었습니다. 브라우저에서 내용을 확인 후 직접 등록 버튼을 눌러주세요.")

    def fill_news_form(
        self,
        title: str = "",
        category_name: str = "",
        category_checkbox: str = "HAEMA NEWS",
        youtube_id: str = "",
        list_image: Optional[str] = None,
        content_images: Optional[list[str]] = None,
    ):
        """
        Fill NEWS registration form.

        - 리스트 이미지: file input near '리스트 이미지'
        - 내용 이미지: editor toolbar '사진' flow (이미지선택 -> 전송하기)
        """
        self._ensure_driver()
        self._log("NEWS 폼 작성을 시작합니다...")

        # 기본값: 미노출 + 카테고리(기본 HAEMA NEWS)
        self._select_radio_by_label("미노출")
        self._select_radio_by_label(category_checkbox or "HAEMA NEWS")

        if category_name:
            self._fill_input_near_label("카테고리명", category_name)
        if title:
            self._fill_input_near_label("제목", title)

        if list_image:
            self._upload_file_near_label("리스트 이미지", list_image)
            self._log("NEWS 리스트 이미지 업로드 완료")

        normalized_youtube_id = self._normalize_youtube_id(youtube_id)
        if normalized_youtube_id:
            youtube_html = self._build_youtube_embed_html(normalized_youtube_id)
            self._set_editor_content(youtube_html)
            self._move_cursor_to_end()
            self._log(f"NEWS 유튜브 삽입 완료: {normalized_youtube_id}")

        if content_images:
            for i, img_path in enumerate(content_images):
                self._insert_image_via_trex(img_path)
                self._log(f"NEWS 내용이미지 {i + 1}/{len(content_images)} 삽입 완료")

        self._log("NEWS 폼 작성이 완료되었습니다. 브라우저에서 내용을 확인 후 직접 등록 버튼을 눌러주세요.")

    @staticmethod
    def _normalize_youtube_id(youtube_input: str) -> str:
        """Extract and validate YouTube video ID from plain ID or URL."""
        value = (youtube_input or "").strip()
        if not value:
            return ""

        # Accept full URL pasted by user as well.
        patterns = [
            r"(?:v=)([A-Za-z0-9_-]{11})",
            r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
            r"(?:embed/)([A-Za-z0-9_-]{11})",
            r"^([A-Za-z0-9_-]{11})$",
        ]
        for pattern in patterns:
            m = re.search(pattern, value)
            if m:
                return m.group(1)
        return ""

    @staticmethod
    def _build_youtube_embed_html(video_id: str) -> str:
        """Build responsive YouTube iframe HTML for NEWS editor."""
        safe_id = (video_id or "").strip()
        return (
            '<div style="position: relative; width: 100%; max-width: 1200px; margin: 0 auto; '
            'padding-bottom: 56.25%; height: 0;">'
            f'<iframe src="https://www.youtube.com/embed/{safe_id}" title="YouTube video player" '
            'frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; '
            'gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" '
            'allowfullscreen style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></iframe>'
            "</div>"
        )

    # ── Text field helpers ──

    def _fill_text_fields(self, memo: MemoData):
        """Fill all text input fields by finding them near their labels."""
        location_value = self._format_address_for_works(memo.대지위치)
        site_area_value = self._format_area_for_works(memo.대지면적)
        building_area_value = self._format_area_for_works(memo.건축면적)
        gross_floor_area_value = self._format_area_for_works(memo.연면적)
        household_value = self._format_households_for_works(memo.세대)
        field_map = [
            ("제목", memo.제목 or memo.프로젝트명),
            ("고객사", memo.고객사),
            ("위치", location_value),
            ("용도", memo.용도),
            ("대지면적", site_area_value),
            ("건축면적", building_area_value),
            ("연면적", gross_floor_area_value),
            ("규모", memo.규모),
            ("세대", household_value),
            ("설계/준공", memo.설계준공),
        ]

        for label_text, value in field_map:
            if not value:
                continue
            try:
                self._fill_input_near_label(label_text, value)
            except Exception as e:
                self._log(f"  필드 '{label_text}' 입력 실패: {e}")

    @staticmethod
    def _format_address_for_works(address: str) -> str:
        """
        Format address for WORKS location input.

        If address length is over 30 characters, remove parenthetical
        segments like '(...)' or '（...）'.
        """
        if not address:
            return ""

        formatted = address.strip()
        if len(formatted) <= 30:
            return formatted

        import re

        formatted = re.sub(r"\s*\([^)]*\)", "", formatted)
        formatted = re.sub(r"\s*（[^）]*）", "", formatted)
        return " ".join(formatted.split()).strip()

    @staticmethod
    def _format_area_for_works(area_text: str) -> str:
        """
        Format area fields for WORKS input with stepwise truncation rules.

        If length exceeds 30:
        1) remove all spaces
        2) remove '㎡'
        3) remove decimal fractions (e.g. 123.45 -> 123)
        """
        if not area_text:
            return ""

        import re

        formatted = area_text.strip()
        if len(formatted) <= 30:
            return formatted

        formatted = "".join(formatted.split())
        if len(formatted) <= 30:
            return formatted

        formatted = formatted.replace("㎡", "")
        if len(formatted) <= 30:
            return formatted

        formatted = re.sub(r"(?<=\d)\.\d+", "", formatted)
        return formatted.strip()

    @staticmethod
    def _format_households_for_works(households: str) -> str:
        """If households text exceeds 30 chars, remove spaces."""
        if not households:
            return ""

        formatted = households.strip()
        if len(formatted) <= 30:
            return formatted

        return "".join(formatted.split())

    def _fill_input_near_label(self, label_text: str, value: str):
        """Find a text input near a table cell containing label_text and fill it."""
        # Strategy: find <th> or <td> containing the label, then find <input> in sibling <td>
        script = """
        var cells = document.querySelectorAll('th, td');
        for (var i = 0; i < cells.length; i++) {
            var text = cells[i].textContent.trim();
            if (text === arguments[0] || text.indexOf(arguments[0]) !== -1) {
                var row = cells[i].closest('tr');
                if (row) {
                    var input = row.querySelector('input[type="text"], input:not([type])');
                    if (input) {
                        input.value = '';
                        return input;
                    }
                }
            }
        }
        return null;
        """
        element = self.driver.execute_script(script, label_text)
        if element:
            element.clear()
            element.send_keys(value)
        else:
            # Fallback: try by name attribute patterns
            possible_names = [label_text.lower().replace("/", "_"), label_text]
            for name in possible_names:
                try:
                    inp = self.driver.find_element(By.CSS_SELECTOR, f"input[name*='{name}']")
                    inp.clear()
                    inp.send_keys(value)
                    return
                except NoSuchElementException:
                    continue

    # ── Checkbox / Radio helpers ──

    def _click_checkbox_by_label(self, label_text: str):
        """Click a checkbox by its adjacent label text."""
        script = """
        var targetText = arguments[0];
        
        // Strategy 1: Find label with exact text match
        var labels = document.querySelectorAll('label');
        for (var i = 0; i < labels.length; i++) {
            var text = labels[i].textContent.trim();
            if (text === targetText) {
                // Try checkbox inside label
                var cb = labels[i].querySelector('input[type="checkbox"]');
                if (cb && !cb.checked) { 
                    cb.click(); 
                    return true; 
                }
                // Try checkbox with for attribute
                var forId = labels[i].getAttribute('for');
                if (forId) {
                    var el = document.getElementById(forId);
                    if (el && el.type === 'checkbox' && !el.checked) { 
                        el.click(); 
                        return true; 
                    }
                }
            }
        }
        
        // Strategy 2: Find checkbox + text node combination (exact match only)
        var allInputs = document.querySelectorAll('input[type="checkbox"]');
        for (var j = 0; j < allInputs.length; j++) {
            // Check next sibling text nodes
            var nextSibling = allInputs[j].nextSibling;
            while (nextSibling) {
                if (nextSibling.nodeType === 3) { // Text node
                    var siblingText = nextSibling.textContent.trim();
                    if (siblingText === targetText && !allInputs[j].checked) {
                        allInputs[j].click();
                        return true;
                    }
                }
                if (nextSibling.nodeType === 1) { // Element node
                    var elemText = nextSibling.textContent.trim();
                    if (elemText === targetText && !allInputs[j].checked) {
                        allInputs[j].click();
                        return true;
                    }
                    break; // Stop at first element sibling
                }
                nextSibling = nextSibling.nextSibling;
            }
            
            // Check parent element text (but only if it matches exactly)
            var parent = allInputs[j].parentElement;
            if (parent) {
                var parentText = parent.textContent.trim();
                if (parentText === targetText && !allInputs[j].checked) {
                    allInputs[j].click();
                    return true;
                }
            }
        }
        
        return false;
        """
        result = self.driver.execute_script(script, label_text)
        if not result:
            self._log(f"  체크박스 '{label_text}'를 찾지 못했습니다.")

    def _select_radio_by_label(self, label_text: str):
        """Select a radio button by its adjacent label text."""
        if not label_text:
            return
        script = """
        var labels = document.querySelectorAll('label');
        for (var i = 0; i < labels.length; i++) {
            var text = labels[i].textContent.trim();
            if (text === arguments[0]) {
                var rb = labels[i].querySelector('input[type="radio"]');
                if (rb) { rb.click(); return true; }
                var forId = labels[i].getAttribute('for');
                if (forId) {
                    var el = document.getElementById(forId);
                    if (el) { el.click(); return true; }
                }
                labels[i].click();
                return true;
            }
        }
        // Fallback: search radio buttons near text
        var allRadios = document.querySelectorAll('input[type="radio"]');
        for (var j = 0; j < allRadios.length; j++) {
            var parent = allRadios[j].parentElement;
            if (parent && parent.textContent.trim().indexOf(arguments[0]) !== -1) {
                allRadios[j].click();
                return true;
            }
        }
        return false;
        """
        result = self.driver.execute_script(script, label_text)
        if not result:
            self._log(f"  라디오 '{label_text}'를 찾지 못했습니다.")

    # ── File upload helper ──

    def _upload_file_near_label(self, label_text: str, file_path: str):
        """Find file input near a label and upload a file via send_keys."""
        abs_path = os.path.abspath(file_path)

        # Find file input in the same table row as the label
        script = """
        var cells = document.querySelectorAll('th, td');
        for (var i = 0; i < cells.length; i++) {
            var text = cells[i].textContent.trim();
            if (text.indexOf(arguments[0]) !== -1) {
                var row = cells[i].closest('tr');
                if (row) {
                    var fileInput = row.querySelector('input[type="file"]');
                    if (fileInput) return fileInput;
                }
            }
        }
        return null;
        """
        file_input = self.driver.execute_script(script, label_text)
        if file_input:
            file_input.send_keys(abs_path)
        else:
            # Fallback: find all file inputs and try by order
            file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            if "리스트" in label_text and len(file_inputs) > 0:
                file_inputs[0].send_keys(abs_path)
            elif "상세" in label_text and len(file_inputs) > 1:
                file_inputs[1].send_keys(abs_path)
            else:
                self._log(f"  파일 입력 '{label_text}'를 찾지 못했습니다.")

    # ── WYSIWYG Editor ──

    def _fill_editor(self, text: str, content_image_paths: list):
        """Fill the WYSIWYG editor: text first, then images via TREX upload dialog."""
        # Step 1: Insert text content
        if text:
            text_html = self._build_text_html(text)
            if content_image_paths:
                text_html += "\n<p><br></p>"
            self._set_editor_content(text_html)
            self._log("  에디터 텍스트 입력 완료")

            # Move cursor to end of editor so images are inserted after text
            self._move_cursor_to_end()
            time.sleep(0.5)

        # Step 2: Insert images via TREX editor image upload
        for i, img_path in enumerate(content_image_paths):
            try:
                self._insert_image_via_trex(img_path)
                self._log(f"  내용이미지 {i + 1}/{len(content_image_paths)} 삽입 완료")
            except Exception as e:
                self._log(f"  내용이미지 {i + 1} 삽입 실패: {e}")

    def _move_cursor_to_end(self):
        """Move cursor to the end of the editor content."""
        # Try iframe editor first
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                self.driver.switch_to.frame(iframe)
                body = self.driver.find_element(By.TAG_NAME, "body")
                if body.get_attribute("contenteditable") == "true" or body.is_displayed():
                    self.driver.execute_script("""
                        var body = document.body;
                        var range = document.createRange();
                        var sel = window.getSelection();
                        range.selectNodeContents(body);
                        range.collapse(false);
                        sel.removeAllRanges();
                        sel.addRange(range);
                        body.focus();
                    """)
                    self.driver.switch_to.default_content()
                    return
                self.driver.switch_to.default_content()
            except Exception:
                self.driver.switch_to.default_content()
                continue

        # Try contenteditable elements on main page
        try:
            self.driver.execute_script("""
                var editables = document.querySelectorAll('[contenteditable="true"]');
                if (editables.length > 0) {
                    var el = editables[0];
                    var range = document.createRange();
                    var sel = window.getSelection();
                    range.selectNodeContents(el);
                    range.collapse(false);
                    sel.removeAllRanges();
                    sel.addRange(range);
                    el.focus();
                }
            """)
        except Exception:
            pass

    def _build_text_html(self, text: str) -> str:
        """Build HTML for text paragraphs only (no images)."""
        font_style = f"font-family: {config.EDITOR_FONT_FAMILY}; font-size: {config.EDITOR_FONT_SIZE};"
        parts = []
        if text:
            for para in text.split("\n"):
                para = para.strip()
                if para:
                    parts.append(f'<p style="{font_style}">{para}</p>')
        return "\n".join(parts)

    def _set_editor_content(self, html: str):
        """Set HTML content in the editor using adaptive detection."""
        strategies = [
            ("iframe 에디터", self._try_iframe_editor),
            ("CKEditor API", self._try_ckeditor),
            ("TinyMCE API", self._try_tinymce),
            ("SmartEditor API", self._try_smarteditor),
            ("contenteditable 요소", self._try_contenteditable),
        ]
        for name, strategy in strategies:
            try:
                if strategy(html):
                    self._log(f"  에디터 방식: {name}")
                    return
            except Exception:
                continue
        self._log("  에디터를 자동으로 찾지 못했습니다.")

    def _insert_image_via_trex(self, image_path: str):
        """Insert image: '사진' 버튼 → '이미지선택' → 파일 선택 → '전송하기'."""
        abs_path = os.path.abspath(image_path)
        main_window = self.driver.current_window_handle

        # Step 1: Click '사진' button in the editor toolbar
        photo_btn = self._find_button_by_text_flexible("사진")
        if not photo_btn:
            raise WorksUploaderError("'사진' 버튼을 찾지 못했습니다.")
        photo_btn.click()
        time.sleep(2)

        # Step 2: Switch to popup window if opened
        switched_to_popup = False
        all_windows = self.driver.window_handles
        if len(all_windows) > 1:
            popup = [w for w in all_windows if w != main_window][-1]
            self.driver.switch_to.window(popup)
            switched_to_popup = True
            time.sleep(1)

        # Also check for iframe within the popup or main page
        try:
            iframes = self.driver.find_elements(By.CSS_SELECTOR, "iframe")
            if iframes:
                # Try the last iframe (usually the dialog)
                for iframe in reversed(iframes):
                    src = iframe.get_attribute("src") or ""
                    if "image" in src or "trex" in src or "upload" in src:
                        self.driver.switch_to.frame(iframe)
                        break
        except Exception:
            pass

        # Step 3: Click '이미지선택' button to open file picker
        try:
            select_btn = self._find_button_by_text_flexible("이미지선택")
            if select_btn:
                # Often '이미지선택' triggers a hidden file input
                # Try to find the associated file input first
                file_input = self._find_file_input_near(select_btn)
                if file_input:
                    file_input.send_keys(abs_path)
                else:
                    # Try any file input on the page
                    file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                    if file_inputs:
                        file_inputs[0].send_keys(abs_path)
                    else:
                        # Click the button and hope for a file input to appear
                        select_btn.click()
                        time.sleep(1)
                        file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                        if file_inputs:
                            file_inputs[0].send_keys(abs_path)
            else:
                # No '이미지선택' button found, try file input directly
                file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                if file_inputs:
                    file_inputs[0].send_keys(abs_path)
                else:
                    raise WorksUploaderError("'이미지선택' 버튼 또는 파일 입력을 찾지 못했습니다.")
        except WorksUploaderError:
            raise
        except Exception as e:
            raise WorksUploaderError(f"이미지 선택 실패: {e}")

        time.sleep(2)

        # Step 4: Click '전송하기' button
        send_btn = self._find_button_by_text_flexible("전송하기")
        if not send_btn:
            # Also try '전송', '올리기', '확인'
            for txt in ["전송", "올리기", "확인", "Upload"]:
                send_btn = self._find_button_by_text_flexible(txt)
                if send_btn:
                    break

        if send_btn:
            send_btn.click()
            time.sleep(3)
        else:
            self._log("  '전송하기' 버튼을 찾지 못했습니다.")

        # Switch back to main window
        try:
            self.driver.switch_to.default_content()
        except Exception:
            pass
        if switched_to_popup:
            try:
                self.driver.switch_to.window(main_window)
            except Exception:
                pass
        time.sleep(1)

    def _find_button_by_text_flexible(self, text: str):
        """Find any clickable element containing exact text (buttons, links, spans, etc.)."""
        # XPath: find elements whose text content matches
        try:
            elements = self.driver.find_elements(
                By.XPATH,
                f"//*[normalize-space(text())='{text}' or normalize-space(.)='{text}']"
            )
            # Prefer buttons/links over generic elements
            for el in elements:
                tag = el.tag_name.lower()
                if tag in ("button", "a", "input"):
                    return el
            if elements:
                return elements[0]
        except Exception:
            pass

        # CSS fallback for value attribute (input buttons)
        try:
            els = self.driver.find_elements(By.CSS_SELECTOR, f"input[value='{text}']")
            if els:
                return els[0]
        except Exception:
            pass

        return None

    def _find_file_input_near(self, element):
        """Find a file input that is a sibling or child near the given element."""
        try:
            # Check parent for file input
            parent = element.find_element(By.XPATH, "..")
            file_inputs = parent.find_elements(By.CSS_SELECTOR, "input[type='file']")
            if file_inputs:
                return file_inputs[0]

            # Check grandparent
            grandparent = parent.find_element(By.XPATH, "..")
            file_inputs = grandparent.find_elements(By.CSS_SELECTOR, "input[type='file']")
            if file_inputs:
                return file_inputs[0]
        except Exception:
            pass
        return None

    @staticmethod
    def _detect_market(yongdo: str, project_title: str = "") -> list:
        """Detect MARKET checkbox values from yongdo (용도) and title strings.
        Returns a list of checkbox labels (can be multiple).
        If no match found, returns ["OTHER"].
        """
        yongdo = yongdo or ""
        project_title = project_title or ""
        if not yongdo and not project_title:
            return []

        has_edu_research = "교육연구시설" in yongdo
        has_school_in_yongdo = "학교" in yongdo
        has_school_in_title = ("학교" in project_title) or ("스쿨" in project_title)
        force_education = (has_edu_research and has_school_in_yongdo) or has_school_in_title
        
        matched_labels = []
        # Check each MARKET category's keywords (except OTHER)
        for label, keywords in config.MARKET_KEYWORD_MAPPING.items():
            if label == "OTHER":  # Skip OTHER for now
                continue
            if label == "RESEARCH & INDUSTRIAL" and force_education and has_edu_research:
                continue
            for keyword in keywords:
                if keyword in yongdo:
                    if label not in matched_labels:
                        matched_labels.append(label)
                    break  # Found a match for this category, move to next category

        if force_education and "EDUCATION" not in matched_labels:
            matched_labels.append("EDUCATION")
        
        # If no matches found, return OTHER
        if not matched_labels:
            matched_labels.append("OTHER")
        
        return matched_labels

    @staticmethod
    def _detect_location(address: str) -> str:
        """Detect LOCATION checkbox value from address string."""
        if not address:
            return ""
        # Check Korean city mappings first
        for location_label, keywords in config.LOCATION_CITY_MAPPING.items():
            for keyword in keywords:
                if keyword in address:
                    return location_label
        # If address is mostly English → 해외
        import re
        korean_chars = re.findall(r"[가-힣]", address)
        alpha_chars = re.findall(r"[a-zA-Z]", address)
        if alpha_chars and len(alpha_chars) > len(korean_chars):
            return "해외"
        return ""

    @staticmethod
    def _detect_year_range(design_year: str) -> str:
        """Detect Year checkbox range from 설계/준공 field value."""
        if not design_year:
            return ""
        import re
        numbers = re.findall(r"\d{4}", design_year)
        if not numbers:
            return ""
        try:
            yr = int(numbers[0])
        except ValueError:
            return ""
        for (low, high), label in config.YEAR_RANGE_MAPPING.items():
            if low <= yr <= high:
                return label
        return ""

    def _try_iframe_editor(self, html: str) -> bool:
        """Try iframe-based editor (common in Korean CMS)."""
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                self.driver.switch_to.frame(iframe)
                body = self.driver.find_element(By.TAG_NAME, "body")
                if body.get_attribute("contenteditable") == "true" or body.tag_name == "body":
                    self.driver.execute_script("document.body.innerHTML = arguments[0];", html)
                    self.driver.switch_to.default_content()
                    return True
                self.driver.switch_to.default_content()
            except Exception:
                self.driver.switch_to.default_content()
                continue
        return False

    def _try_ckeditor(self, html: str) -> bool:
        """Try CKEditor API."""
        script = """
        if (typeof CKEDITOR !== 'undefined' && CKEDITOR.instances) {
            var keys = Object.keys(CKEDITOR.instances);
            if (keys.length > 0) {
                CKEDITOR.instances[keys[0]].setData(arguments[0]);
                return true;
            }
        }
        return false;
        """
        return self.driver.execute_script(script, html)

    def _try_tinymce(self, html: str) -> bool:
        """Try TinyMCE API."""
        script = """
        if (typeof tinymce !== 'undefined' && tinymce.editors && tinymce.editors.length > 0) {
            tinymce.editors[0].setContent(arguments[0]);
            return true;
        }
        return false;
        """
        return self.driver.execute_script(script, html)

    def _try_smarteditor(self, html: str) -> bool:
        """Try Naver SmartEditor API (common in Korean websites)."""
        script = """
        if (typeof oEditors !== 'undefined' && oEditors.length > 0) {
            oEditors.getById['content'].exec('SET_CONTENTS', [arguments[0]]);
            return true;
        }
        // Try alternative SmartEditor2 pattern
        if (typeof oEditors !== 'undefined') {
            try {
                var editors = oEditors.getById;
                for (var key in editors) {
                    if (editors.hasOwnProperty(key)) {
                        editors[key].exec('SET_CONTENTS', [arguments[0]]);
                        return true;
                    }
                }
            } catch(e) {}
        }
        return false;
        """
        return self.driver.execute_script(script, html)

    def _try_contenteditable(self, html: str) -> bool:
        """Try contenteditable div/element."""
        script = """
        var editables = document.querySelectorAll('[contenteditable="true"]');
        if (editables.length > 0) {
            editables[0].innerHTML = arguments[0];
            return true;
        }
        return false;
        """
        return self.driver.execute_script(script, html)

    # ── Utility ──

    def _ensure_driver(self):
        """Ensure browser is running."""
        if not self.driver:
            raise WorksUploaderError("브라우저가 시작되지 않았습니다. start_browser()를 먼저 호출하세요.")

    def _wait_for(self, by: By, selector: str, timeout: int = 10):
        """Wait for element to be present and return it."""
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )

    def _find_element_by_text(self, text: str):
        """Find a clickable element containing the given text."""
        # Try link/button text first
        for tag in ["a", "button", "input[type='button']", "input[type='submit']"]:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, tag)
                for el in elements:
                    el_text = el.text.strip() if el.text else ""
                    el_value = el.get_attribute("value") or ""
                    if text in el_text or text in el_value:
                        return el
            except Exception:
                continue

        # XPath fallback
        try:
            return self.driver.find_element(By.XPATH, f"//*[contains(text(), '{text}')]")
        except NoSuchElementException:
            return None
