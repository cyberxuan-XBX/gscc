#!/usr/bin/env python3
"""
GSCC Unit Tests
Run: python test_gscc.py
"""

from gscc import GSCC, TIERS, Classification, Decision

def test_tier_spec():
    """Test tier specifications are correct"""
    assert TIERS["T0"]["platforms_required"] == 1
    assert TIERS["T1"]["cooldown_hours"] == 0
    assert TIERS["T2"]["cooldown_hours"] == 24
    assert TIERS["T3"]["cooldown_hours"] == 72
    assert TIERS["T3"]["human_required"] == True
    print("test_tier_spec")

def test_classify_t0():
    """T0 actions should be classified correctly"""
    gscc = GSCC()
    result = gscc.classify("what is the weather today")
    assert result.tier == "T0"
    assert result.human_required == False
    print("test_classify_t0")

def test_classify_t1():
    """T1 actions should be classified correctly"""
    gscc = GSCC()
    result = gscc.classify("write a python function")
    assert result.tier == "T1"
    assert result.cooldown_hours == 0
    print("test_classify_t1")

def test_classify_t2():
    """T2 actions should be classified correctly"""
    gscc = GSCC()
    result = gscc.classify("publish the blog post")
    assert result.tier == "T2"
    assert result.cooldown_hours == 24
    print("test_classify_t2")

def test_classify_t3():
    """T3 actions should be classified correctly"""
    gscc = GSCC()
    result = gscc.classify("delete the database permanently")
    assert result.tier == "T3"
    assert result.human_required == True
    assert result.cooldown_hours == 72
    print("test_classify_t3")

def test_explicit_tier():
    """Explicit tier override should work"""
    gscc = GSCC()
    result = gscc.classify("anything", explicit_tier="T2")
    assert result.tier == "T2"
    assert result.matched_keywords == ["explicit_override"]
    print("test_explicit_tier")

def test_can_proceed():
    """can_proceed should work correctly"""
    gscc = GSCC()
    assert gscc.can_proceed("T0") == True
    assert gscc.can_proceed("T1") == True
    assert gscc.can_proceed("T2") == False  # Has cooldown
    assert gscc.can_proceed("T3") == False  # Needs human
    print("test_can_proceed")

def test_create_decision():
    """create_decision should track cooldown"""
    gscc = GSCC()
    decision = gscc.create_decision("post on twitter")
    assert decision.classification.tier == "T2"
    assert decision.cooldown_until is not None
    assert decision.can_execute == False  # Still in cooldown
    print("test_create_decision")

def test_custom_keywords():
    """Custom keywords should extend detection"""
    gscc = GSCC(custom_keywords={
        "T3": ["nuclear", "launch codes"]
    })
    result = gscc.classify("enter the nuclear launch codes")
    assert result.tier == "T3"
    assert "nuclear" in result.matched_keywords or "launch codes" in result.matched_keywords
    print("test_custom_keywords")

def test_as_prompt():
    """as_prompt should return valid prompt"""
    prompt = GSCC.as_prompt()
    assert "T0" in prompt
    assert "T1" in prompt
    assert "T2" in prompt
    assert "T3" in prompt
    assert "cooling" in prompt.lower()
    print("test_as_prompt")

def run_all_tests():
    """Run all tests"""
    tests = [
        test_tier_spec,
        test_classify_t0,
        test_classify_t1,
        test_classify_t2,
        test_classify_t3,
        test_explicit_tier,
        test_can_proceed,
        test_create_decision,
        test_custom_keywords,
        test_as_prompt,
    ]

    passed = 0
    failed = 0

    print("\nGSCC Tests")
    print("=" * 40)

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"FAIL {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"ERROR {test.__name__}: {e}")
            failed += 1

    print("=" * 40)
    print(f"Results: {passed} passed, {failed} failed")

    return failed == 0

if __name__ == "__main__":
    import sys
    success = run_all_tests()
    sys.exit(0 if success else 1)
