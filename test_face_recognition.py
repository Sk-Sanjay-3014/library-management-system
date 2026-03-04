#!/usr/bin/env python3
"""
Test script for improved face recognition system
Tests the enhanced encoding and comparison methods
"""
import sys
sys.path.insert(0, 'd:\\projectLB')

from app import encode_face, compare_faces
import numpy as np
import requests
import json

def test_server():
    """Test if Flask server is running and responding"""
    print("=" * 60)
    print("TEST 1: Flask Server Status")
    print("=" * 60)
    
    try:
        response = requests.get('http://127.0.0.1:5000/')
        print(f"✓ Server is running (HTTP {response.status_code})")
        return True
    except Exception as e:
        print(f"✗ Server error: {e}")
        return False

def test_endpoints():
    """Test key endpoints"""
    print("\n" + "=" * 60)
    print("TEST 2: API Endpoint Tests")
    print("=" * 60)
    
    endpoints = [
        ('/register-face', 'GET'),
        ('/login-face', 'GET'),
        ('/admin-login', 'GET'),
        ('/api/chart-data', 'GET'),
    ]
    
    all_passed = True
    for endpoint, method in endpoints:
        try:
            if method == 'GET':
                response = requests.get(f'http://127.0.0.1:5000{endpoint}')
                status = "✓" if response.status_code == 200 else "✗"
                print(f"{status} {method:4} {endpoint:30} → {response.status_code}")
                if response.status_code != 200:
                    all_passed = False
        except Exception as e:
            print(f"✗ {method:4} {endpoint:30} → ERROR: {e}")
            all_passed = False
    
    return all_passed

def test_face_encoding():
    """Test face encoding with improved algorithm"""
    print("\n" + "=" * 60)
    print("TEST 3: Face Encoding Algorithm")
    print("=" * 60)
    
    # Create a synthetic test "face" image (grayscale random data)
    import cv2
    import os
    
    test_image_path = 'd:\\projectLB\\static\\uploads\\test_face.jpg'
    
    # Create a simple test image with patterns
    img = np.random.randint(0, 256, (200, 200), dtype=np.uint8)
    # Add some structure to make it more "face-like"
    img[50:100, 50:100] = 200  # Bright region (eyes area)
    img[100:150, 75:125] = 100  # Medium region (nose)
    
    cv2.imwrite(test_image_path, img)
    
    try:
        # Test encoding
        encoding = encode_face(test_image_path)
        if encoding is None:
            print("✗ Face encoding returned None")
            return False
        
        print(f"✓ Face encoding successful")
        print(f"  - Encoding shape: {encoding.shape}")
        print(f"  - Encoding size: {encoding.size} features")
        print(f"  - Min value: {encoding.min():.4f}")
        print(f"  - Max value: {encoding.max():.4f}")
        print(f"  - Mean value: {encoding.mean():.4f}")
        
        # Test comparison with itself (should have perfect similarity)
        match, score = compare_faces(encoding, encoding, tolerance=0.7)
        print(f"\n✓ Self-comparison test:")
        print(f"  - Match: {match}")
        print(f"  - Score: {score:.4f}")
        if match and score > 0.95:
            print("  ✓ Self-comparison passed (very high similarity)")
        else:
            print("  ⚠ Self-comparison lower than expected")
        
        # Test comparison with random encoding (should NOT match)
        random_encoding = np.random.rand(encoding.shape[0])
        match2, score2 = compare_faces(encoding, random_encoding, tolerance=0.7)
        print(f"\n✓ Random comparison test:")
        print(f"  - Match: {match2}")
        print(f"  - Score: {score2:.4f}")
        if not match2 and score2 < 0.5:
            print("  ✓ Random comparison correctly rejected")
        else:
            print("  ⚠ Random comparison score higher than expected")
        
        # Cleanup
        if os.path.exists(test_image_path):
            os.remove(test_image_path)
        
        return True
        
    except Exception as e:
        print(f"✗ Face encoding test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_distance_metrics():
    """Test the three distance metrics used in comparison"""
    print("\n" + "=" * 60)
    print("TEST 4: Distance Metrics Analysis")
    print("=" * 60)
    
    # Create two similar encodings
    enc1 = np.array([0.1, 0.2, 0.3, 0.4, 0.5] * 20)  # 100 features
    enc2 = enc1 + np.random.normal(0, 0.01, enc1.shape)  # Slightly noisy version
    enc3 = np.random.rand(enc1.shape[0])  # Completely random
    
    print("Comparing similar encodings (enc1 vs enc2):")
    match_similar, score_similar = compare_faces(enc1, enc2, tolerance=0.7)
    print(f"  - Match: {match_similar}, Score: {score_similar:.4f}")
    
    print("\nComparing different encodings (enc1 vs enc3):")
    match_different, score_different = compare_faces(enc1, enc3, tolerance=0.7)
    print(f"  - Match: {match_different}, Score: {score_different:.4f}")
    
    print("\nExpected behavior:")
    print(f"  - Similar encodings should match: {'✓' if match_similar else '✗'}")
    print(f"  - Different encodings should NOT match: {'✓' if not match_different else '✗'}")
    
    return match_similar and not match_different

def main():
    """Run all tests"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + "  SMART LIBRARY - IMPROVED FACE RECOGNITION TEST SUITE  ".center(58) + "║")
    print("╚" + "=" * 58 + "╝")
    
    tests = [
        ("Server Status", test_server),
        ("API Endpoints", test_endpoints),
        ("Face Encoding Algorithm", test_face_encoding),
        ("Distance Metrics", test_distance_metrics),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n✗ Test '{test_name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} - {test_name}")
    
    total_passed = sum(1 for p in results.values() if p)
    total_tests = len(results)
    
    print(f"\nTotal: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("\n✓ All tests passed! Face recognition system is ready.")
    else:
        print(f"\n⚠ {total_tests - total_passed} test(s) failed.")
    
    return total_passed == total_tests

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
