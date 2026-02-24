"""
Configuration constants for the Image Resizer application.
"""

# Supported image formats
SUPPORTED_FORMATS = [
    ("이미지 파일", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff"),
    ("JPEG", "*.jpg *.jpeg"),
    ("PNG", "*.png"),
    ("BMP", "*.bmp"),
    ("GIF", "*.gif"),
    ("TIFF", "*.tiff"),
    ("모든 파일", "*.*")
]

# Save formats
SAVE_FORMATS = [
    ("JPEG", "*.jpg"),
    ("PNG", "*.png"),
    ("BMP", "*.bmp"),
    ("GIF", "*.gif"),
    ("TIFF", "*.tiff")
]

# GUI Configuration
WINDOW_TITLE = "이미지 크기 조정 도구"
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 650

# Preview configuration
PREVIEW_MAX_WIDTH = 500
PREVIEW_MAX_HEIGHT = 400

# Image processing configuration
DEFAULT_JPEG_QUALITY = 95
RESAMPLING_METHOD = "LANCZOS"  # Pillow resampling method

# Preset percentages
PRESET_PERCENTAGES = [25, 50, 75, 150, 200]

# UI Colors
COLOR_BG = "#f0f0f0"
COLOR_PREVIEW_BG = "#ffffff"
COLOR_BUTTON = "#4CAF50"
COLOR_BUTTON_HOVER = "#45a049"
COLOR_PRESET_BUTTON = "#2196F3"

# ===== WORKS Uploader Configuration =====

# Admin panel URL
ADMIN_URL = "https://www.haemaarch.com/gsadmin/"
ADMIN_LOGIN_URL = "https://www.haemaarch.com/gsadmin/"
WORKS_BOARD_URL = "https://www.haemaarch.com/gsadmin/bbs/works.php"
WORKS_REGISTER_URL = "https://www.haemaarch.com/gsadmin/bbs/works_form.php?returnURL=%2Fgsadmin%2Fbbs%2Fworks.php&lang=1"
NEWS_BOARD_URL = "https://www.haemaarch.com/gsadmin/bbs/news.php"
NEWS_REGISTER_URL = "https://www.haemaarch.com/gsadmin/bbs/news_form.php?returnURL=%2Fgsadmin%2Fbbs%2Fnews.php&lang=1"

# Selenium settings
SELENIUM_IMPLICIT_WAIT = 10
SELENIUM_PAGE_LOAD_TIMEOUT = 30

# Image resize target widths (px)
LIST_IMAGE_WIDTH_LANDSCAPE = 880
LIST_IMAGE_WIDTH_PORTRAIT = 420
DETAIL_IMAGE_WIDTH = 1800
CONTENT_IMAGE_WIDTH = 1024
NEWS_LIST_IMAGE_WIDTH = 400

# Image file name prefixes (Korean)
PREFIX_LIST_IMAGE = "리스트이미지"
PREFIX_DETAIL_IMAGE = "상세이미지"
PREFIX_CONTENT_IMAGE = "내용이미지"

# MARKET mapping: 용도 키워드 → English checkbox label
# IMPORTANT: Keywords are checked in order. More specific keywords should come first.
# Each key is the checkbox label, value is a list of Korean keywords to match
MARKET_KEYWORD_MAPPING = {
    "URBAN & HOUSING": ["공동주택"],
    "OFFICE": ["업무시설"],
    "CULTURAL & ASSEMBLY": ["문화 및 집회시설", "운동시설", "수련시설"],
    "EDUCATION": [],
    "HEALTHCARE & WELFARE": ["의료시설"],
    "TRANSPORTATION": ["관광휴게시설", "운수시설", "정류장", "주차장"],
    "RESEARCH & INDUSTRIAL": ["교육연구시설"],
    "OTHER": [],  # Catch-all for anything not matched above
}

# Legacy mapping for backward compatibility (kept for reference)
MARKET_MAPPING = {
    "도시주거": "URBAN & HOUSING",
    "업무": "OFFICE",
    "문화집회": "CULTURAL & ASSEMBLY",
    "교육": "EDUCATION",
    "의료복지": "HEALTHCARE & WELFARE",
    "교통": "TRANSPORTATION",
    "연구산업": "RESEARCH & INDUSTRIAL",
    "기타": "OTHER",
}

# LOCATION options (used as-is in checkboxes)
LOCATION_OPTIONS = ["서울", "경기도", "강원도", "충청도", "전라도", "경상도", "제주도", "해외"]

# LOCATION auto-detection: address keywords → checkbox label
LOCATION_CITY_MAPPING = {
    "서울": [
        "서울", "서울특별시",
    ],
    "경기도": [
        "경기도", "수원시", "성남시", "의정부시", "안양시", "부천시", "광명시", "평택시",
        "동두천시", "안산시", "고양시", "과천시", "구리시", "남양주시", "오산시", "시흥시",
        "군포시", "의왕시", "하남시", "용인시", "파주시", "이천시", "안성시", "김포시",
        "화성시", "광주시", "양주시", "포천시", "여주시",
    ],
    "강원도": [
        "강원도", "강원특별자치도", "춘천시", "원주시", "강릉시", "동해시", "태백시",
        "속초시", "삼척시",
    ],
    "충청도": [
        "충청도", "충청남도", "충청북도", "대전광역시", "대전", "세종특별자치시", "세종시", "세종",
        "청주시", "충주시", "제천시", "천안시", "공주시", "보령시", "아산시", "서산시",
        "논산시", "계룡시", "당진시",
    ],
    "전라도": [
        "전라도", "전라남도", "전라북도", "전북특별자치도", "광주광역시",
        "전주시", "군산시", "익산시", "정읍시", "남원시", "김제시",
        "목포시", "여수시", "순천시", "나주시", "광양시",
    ],
    "경상도": [
        "경상도", "경상남도", "경상북도", "부산광역시", "부산", "대구광역시", "대구",
        "울산광역시", "울산", "포항시", "경주시", "김천시", "안동시", "구미시", "영주시",
        "영천시", "상주시", "문경시", "경산시", "창원시", "진주시", "통영시", "사천시",
        "김해시", "밀양시", "거제시", "양산시",
    ],
    "제주도": [
        "제주도", "제주특별자치도", "제주시", "서귀포시",
    ],
}

# Year range mapping: year → checkbox label
YEAR_RANGE_MAPPING = {
    (2000, 2010): "2000~2010",
    (2010, 2014): "2010~2014",
    (2015, 2019): "2015~2019",
    (2020, 2026): "2020~2026",
}

# WYSIWYG editor settings
EDITOR_FONT_FAMILY = "Pretendard"
EDITOR_FONT_SIZE = "18px"

# App window (updated for tab layout)
APP_TITLE = "해마종합건축사무소 도구"
APP_WIDTH = 950
APP_HEIGHT = 700
