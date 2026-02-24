"""
MARKET 자동 감지 테스트 (수정 버전)
"""
from works_uploader import WorksUploader

# 테스트 케이스
test_cases = [
    {"용도": "교육연구시설", "제목": "", "expected": "RESEARCH & INDUSTRIAL"},
    {"용도": "교육연구시설 학교", "제목": "", "expected": "EDUCATION"},
    {"용도": "교육연구시설", "제목": "OO 스쿨 증축", "expected": "EDUCATION"},
    {"용도": "공동주택", "expected": "URBAN & HOUSING"},
    {"용도": "업무시설", "expected": "OFFICE"},
    {"용도": "문화 및 집회시설", "expected": "CULTURAL & ASSEMBLY"},
    {"용도": "운동시설", "expected": "CULTURAL & ASSEMBLY"},    
    {"용도": "의료시설", "expected": "HEALTHCARE & WELFARE"},
    {"용도": "운수시설", "expected": "TRANSPORTATION"},
    {"용도": "관광휴게시설", "expected": "TRANSPORTATION"},
    {"용도": "제1종 근린생활시설", "expected": "OTHER"},  # 매칭되지 않는 경우
    {"용도": "판매시설", "expected": "OTHER"},
]

print("=" * 80)
print("MARKET 자동 감지 테스트 (정확한 키워드 매칭)")
print("=" * 80)

all_passed = True
for i, case in enumerate(test_cases, 1):
    result = WorksUploader._detect_market(case['용도'], case.get('제목', ''))
    result_str = ', '.join(result) if result else '(감지 실패)'
    expected = case['expected']
    
    passed = expected in result_str
    status = "[PASS]" if passed else "[FAIL]"
    
    if not passed:
        all_passed = False
    
    print(f"\n테스트 {i}: {status}")
    print(f"  용도: {case['용도']}")
    print(f"  기대값: {expected}")
    print(f"  결과값: {result_str}")

print("\n" + "=" * 80)
if all_passed:
    print("[성공] 모든 테스트 통과!")
else:
    print("[실패] 일부 테스트 실패")
print("=" * 80)
