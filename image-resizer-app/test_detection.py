"""
간단한 테스트: LOCATION과 Year 자동 감지 확인
"""
from works_uploader import WorksUploader

# 테스트 케이스
test_cases = [
    ("서귀포시 표선면 가시리 산 76", "2025"),
    ("경기도 시흥시 거모동 986-2일원", "2014"),
    ("서울특별시 강남구", "2010"),
    ("부산광역시 해운대구", "2019"),
]

print("=" * 60)
print("LOCATION & Year 자동 감지 테스트")
print("=" * 60)

for address, year in test_cases:
    location = WorksUploader._detect_location(address)
    year_range = WorksUploader._detect_year_range(year)
    
    print(f"\n대지위치: {address}")
    print(f"  → LOCATION: {location or '(감지 실패)'}")
    print(f"설계/준공: {year}")
    print(f"  → Year: {year_range or '(감지 실패)'}")

print("\n" + "=" * 60)
print("테스트 완료!")
print("=" * 60)
