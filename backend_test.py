#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Cebu App
Tests all authentication, posts, comments, and admin functionality
"""

import requests
import json
import os
from datetime import datetime

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except:
        pass
    return "http://localhost:8001"

BASE_URL = get_backend_url()
API_URL = f"{BASE_URL}/api"

print(f"Testing backend at: {API_URL}")

# Global variables to store tokens and IDs
user_token = None
admin_token = None
post_id_1 = None
post_id_2 = None

def test_auth_register_user():
    """Test 1: Register a regular user"""
    global user_token
    print("\n=== Test 1: Register Regular User ===")
    
    url = f"{API_URL}/auth/register"
    data = {
        "username": "testuser",
        "password": "testpass123",
        "barangay": "Apas",
        "role": "user"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            user_token = result.get('token')
            print(f"✅ User registered successfully")
            print(f"Token: {user_token[:20]}...")
            print(f"User ID: {result['user']['id']}")
            return True
        elif response.status_code == 400 and "already exists" in response.text:
            print(f"✅ User already exists - will use login instead")
            return True
        else:
            print(f"❌ Registration failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_auth_register_admin():
    """Test 2: Register an admin user"""
    global admin_token
    print("\n=== Test 2: Register Admin User ===")
    
    url = f"{API_URL}/auth/register"
    data = {
        "username": "admin",
        "password": "admin123",
        "barangay": "Capitol Site",
        "role": "admin"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            admin_token = result.get('token')
            print(f"✅ Admin registered successfully")
            print(f"Token: {admin_token[:20]}...")
            print(f"Admin ID: {result['user']['id']}")
            return True
        elif response.status_code == 400 and "already exists" in response.text:
            print(f"✅ Admin already exists - will use login instead")
            return True
        else:
            print(f"❌ Admin registration failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_auth_login():
    """Test 3: Login with testuser"""
    global user_token
    print("\n=== Test 3: Login with testuser ===")
    
    url = f"{API_URL}/auth/login"
    data = {
        "username": "testuser",
        "password": "testpass123"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            user_token = result.get('token')  # Update token from login
            print(f"✅ Login successful")
            print(f"Token: {user_token[:20]}...")
            return True
        else:
            print(f"❌ Login failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_auth_login_admin():
    """Test 3.5: Login with admin"""
    global admin_token
    print("\n=== Test 3.5: Login with admin ===")
    
    url = f"{API_URL}/auth/login"
    data = {
        "username": "admin",
        "password": "admin123"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            admin_token = result.get('token')
            print(f"✅ Admin login successful")
            print(f"Token: {admin_token[:20]}...")
            return True
        else:
            print(f"❌ Admin login failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_auth_me():
    """Test 4: Get current user info"""
    print("\n=== Test 4: Get Current User Info ===")
    
    if not user_token:
        print("❌ No user token available")
        return False
    
    url = f"{API_URL}/auth/me"
    headers = {"Authorization": f"Bearer {user_token}"}
    
    try:
        response = requests.get(url, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ User info retrieved successfully")
            print(f"Username: {result.get('username')}")
            print(f"Role: {result.get('role')}")
            print(f"Barangay: {result.get('barangay')}")
            return True
        else:
            print(f"❌ Failed to get user info: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_create_post_1():
    """Test 5: Create first post"""
    global post_id_1
    print("\n=== Test 5: Create First Post ===")
    
    if not user_token:
        print("❌ No user token available")
        return False
    
    url = f"{API_URL}/posts"
    headers = {"Authorization": f"Bearer {user_token}"}
    data = {
        "title": "Broken Street Light",
        "description": "The street light on Main Street is broken",
        "barangay": "Apas",
        "category": "Infrastructure",
        "images": []
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            post_id_1 = result.get('id')
            print(f"✅ Post created successfully")
            print(f"Post ID: {post_id_1}")
            print(f"Title: {result.get('title')}")
            return True
        else:
            print(f"❌ Failed to create post: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_create_post_2():
    """Test 6: Create second post"""
    global post_id_2
    print("\n=== Test 6: Create Second Post ===")
    
    if not user_token:
        print("❌ No user token available")
        return False
    
    url = f"{API_URL}/posts"
    headers = {"Authorization": f"Bearer {user_token}"}
    data = {
        "title": "Garbage Collection Issue",
        "description": "Garbage not collected for 2 weeks",
        "barangay": "Guadalupe",
        "category": "Cleanliness",
        "images": []
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            post_id_2 = result.get('id')
            print(f"✅ Post created successfully")
            print(f"Post ID: {post_id_2}")
            print(f"Title: {result.get('title')}")
            return True
        else:
            print(f"❌ Failed to create post: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_get_all_posts():
    """Test 7: Get all posts"""
    print("\n=== Test 7: Get All Posts ===")
    
    url = f"{API_URL}/posts"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Retrieved {len(result)} posts")
            for i, post in enumerate(result[:2]):  # Show first 2 posts
                print(f"Post {i+1}: {post.get('title')} - {post.get('barangay')}")
            return True
        else:
            print(f"❌ Failed to get posts: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_filter_posts_by_barangay():
    """Test 8: Filter posts by barangay"""
    print("\n=== Test 8: Filter Posts by Barangay (Apas) ===")
    
    url = f"{API_URL}/posts?barangay=Apas"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Retrieved {len(result)} posts from Apas")
            for post in result:
                print(f"Post: {post.get('title')} - Barangay: {post.get('barangay')}")
            return True
        else:
            print(f"❌ Failed to filter posts: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_filter_posts_by_category():
    """Test 9: Filter posts by category"""
    print("\n=== Test 9: Filter Posts by Category (Infrastructure) ===")
    
    url = f"{API_URL}/posts?category=Infrastructure"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Retrieved {len(result)} Infrastructure posts")
            for post in result:
                print(f"Post: {post.get('title')} - Category: {post.get('category')}")
            return True
        else:
            print(f"❌ Failed to filter posts: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_get_specific_post():
    """Test 10: Get specific post details"""
    print("\n=== Test 10: Get Specific Post Details ===")
    
    if not post_id_1:
        print("❌ No post ID available")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Post details retrieved successfully")
            print(f"Title: {result.get('title')}")
            print(f"Upvote Count: {result.get('upvote_count')}")
            print(f"Comment Count: {result.get('comment_count')}")
            return True
        else:
            print(f"❌ Failed to get post details: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_upvote_post():
    """Test 11: Upvote a post"""
    print("\n=== Test 11: Upvote Post ===")
    
    if not post_id_1 or not user_token:
        print("❌ Missing post ID or user token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/upvote"
    headers = {"Authorization": f"Bearer {user_token}"}
    
    try:
        response = requests.post(url, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Post upvoted successfully")
            print(f"Upvote Count: {result.get('upvote_count')}")
            print(f"Upvoted: {result.get('upvoted')}")
            return True
        else:
            print(f"❌ Failed to upvote post: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_upvote_toggle():
    """Test 12: Toggle upvote (remove upvote)"""
    print("\n=== Test 12: Toggle Upvote (Remove) ===")
    
    if not post_id_1 or not user_token:
        print("❌ Missing post ID or user token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/upvote"
    headers = {"Authorization": f"Bearer {user_token}"}
    
    try:
        response = requests.post(url, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Upvote toggled successfully")
            print(f"Upvote Count: {result.get('upvote_count')}")
            print(f"Upvoted: {result.get('upvoted')}")
            return True
        else:
            print(f"❌ Failed to toggle upvote: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_add_comment_user():
    """Test 13: Add comment as user"""
    print("\n=== Test 13: Add Comment as User ===")
    
    if not post_id_1 or not user_token:
        print("❌ Missing post ID or user token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/comments"
    headers = {"Authorization": f"Bearer {user_token}"}
    data = {
        "text": "I also noticed this issue"
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Comment added successfully")
            print(f"Comment ID: {result.get('id')}")
            print(f"Text: {result.get('text')}")
            return True
        else:
            print(f"❌ Failed to add comment: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_add_comment_admin():
    """Test 14: Add comment as admin"""
    print("\n=== Test 14: Add Comment as Admin ===")
    
    if not post_id_1 or not admin_token:
        print("❌ Missing post ID or admin token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/comments"
    headers = {"Authorization": f"Bearer {admin_token}"}
    data = {
        "text": "This needs immediate attention"
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Admin comment added successfully")
            print(f"Comment ID: {result.get('id')}")
            print(f"Text: {result.get('text')}")
            return True
        else:
            print(f"❌ Failed to add admin comment: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_get_comments():
    """Test 15: Get all comments for a post"""
    print("\n=== Test 15: Get All Comments ===")
    
    if not post_id_1:
        print("❌ No post ID available")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/comments"
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Retrieved {len(result)} comments")
            for i, comment in enumerate(result):
                print(f"Comment {i+1}: {comment.get('text')} - by {comment.get('author_username')}")
            return True
        else:
            print(f"❌ Failed to get comments: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_admin_status_update_success():
    """Test 16: Update status as admin (should work)"""
    print("\n=== Test 16: Admin Status Update (Success) ===")
    
    if not post_id_1 or not admin_token:
        print("❌ Missing post ID or admin token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/status"
    headers = {"Authorization": f"Bearer {admin_token}"}
    data = {
        "status": "in_progress"
    }
    
    try:
        response = requests.patch(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print(f"✅ Status updated successfully by admin")
            return True
        else:
            print(f"❌ Failed to update status: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_user_status_update_fail():
    """Test 17: Try to update status as regular user (should fail)"""
    print("\n=== Test 17: User Status Update (Should Fail) ===")
    
    if not post_id_1 or not user_token:
        print("❌ Missing post ID or user token")
        return False
    
    url = f"{API_URL}/posts/{post_id_1}/status"
    headers = {"Authorization": f"Bearer {user_token}"}
    data = {
        "status": "resolved"
    }
    
    try:
        response = requests.patch(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 403:
            print(f"✅ Correctly blocked user from updating status (403 Forbidden)")
            return True
        elif response.status_code == 200:
            print(f"❌ ERROR: User was allowed to update status (should be blocked)")
            return False
        else:
            print(f"❌ Unexpected response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def run_all_tests():
    """Run all tests in sequence"""
    print("🚀 Starting Cebu App Backend API Tests")
    print("=" * 50)
    
    tests = [
        test_auth_register_user,
        test_auth_register_admin,
        test_auth_login,
        test_auth_login_admin,
        test_auth_me,
        test_create_post_1,
        test_create_post_2,
        test_get_all_posts,
        test_filter_posts_by_barangay,
        test_filter_posts_by_category,
        test_get_specific_post,
        test_upvote_post,
        test_upvote_toggle,
        test_add_comment_user,
        test_add_comment_admin,
        test_get_comments,
        test_admin_status_update_success,
        test_user_status_update_fail
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
            failed += 1
    
    print("\n" + "=" * 50)
    print("🏁 TEST SUMMARY")
    print("=" * 50)
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"📊 Total: {passed + failed}")
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED!")
    else:
        print(f"⚠️  {failed} tests failed - check logs above")
    
    return failed == 0

if __name__ == "__main__":
    run_all_tests()