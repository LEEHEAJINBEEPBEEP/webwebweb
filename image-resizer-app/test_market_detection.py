"""
간단한 테스트: MARKET, LOCATION, Year 자동 감지 확인
"""
from works_uploader import WorksUploader

# 테스트 케이스
test_cases = [
    {
        "용도": "교육연구시설",
        "대지위치": "김제시 부량면 신용리 432",
        "설계준공": "2018",
    },
    {
        "용도": "문화 및 집회시설",
        "대지위치": "서울특별시 강남구",
        "설계준공": "2025",
    },
    {
        "용도": "업무시설, 문화시설",  # 중복 테스트
        "대지위치": "부산광역시 해운대구",
        "설계준공": "2014",
    },
]

print("=" * 70)
print("MARKET, LOCATION & Year 자동 감지 테스트")
print("=" * 70)

for i, case in enumerate(test_cases, 1):
    print(f"\n테스트 케이스 {i}:")
    print(f"  용도: {case['용도']}")
    print(f"  대지위치: {case['대지위치']}")
    print(f"  설계/준공: {case['설계준공']}")
    print()
    
    market = WorksUploader._detect_market(case['용도'])
    location = WorksUploader._detect_location(case['대지위치'])
    year = WorksUploader._detect_year_range(case['설계준공'])
    
    print(f"  → MARKET: {', '.join(market) if market else '(감지 실패)'}")
    print(f"  → LOCATION: {location or '(감지 실패)'}")
    print(f"  → Year: {year or '(감지 실패)'}")

print("\n" + "=" * 70)
print("테스트 완료!")
print("=" * 70)
